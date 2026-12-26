"""What each job does. Restoration itself is src.restoration_service, used as it is; this file only chains it with
the optional enhancers and turns their callbacks into named progress stages."""
import logging
from dataclasses import asdict, dataclass, replace
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from api.jobs import Context
from src.enhancers import EnhancerError, Enhancers
from src.restoration_service import (ENGINES, MAX_SIDE_CLASSICAL, ImageValidationError, RestorationError,
                                     RestorationService, RestoreOptions, encode_image, make_zip, shared_max_side,
                                     thumbnail, unique_names, working_image)

logger = logging.getLogger(__name__)
SAFE_ERRORS = (ImageValidationError, RestorationError, EnhancerError)
# Order from the measured synthetic scores in docs/REPORT.md (Pix2Pix is best); classical needs no weights.
AUTO_ENGINES = ("pix2pix", "ours_full", "ours_nofuse", "ours_local", "classical")


@dataclass
class Extras:
    colorize: bool = False
    faces: bool = False
    upscale: int = 1                     # 1 = off, 2 or 4


def auto_options(img: np.ndarray, status: Dict[str, dict]) -> Tuple[RestoreOptions, List[str]]:
    """Settings for one-click restore, from simple measurements of the photo. Returns (options, reasons)."""
    engine = next(e for e in AUTO_ENGINES if status[e]["available"])
    small = thumbnail(img, 512)
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    # Immerkaer's noise estimate: the response to this kernel ignores flat areas and straight edges
    k = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32)
    noise = float(np.median(np.abs(cv2.filter2D(gray.astype(np.float32), -1, k)))) / 0.6745 / 6.0
    lo, hi = np.percentile(gray, (2, 98))
    means = small.reshape(-1, 3).mean(0)
    cast = float(means.max() - means.min())
    opts = RestoreOptions(engine=engine, max_side=MAX_SIDE_CLASSICAL,
                          denoise=round(float(np.clip((noise - 1.5) / 20, 0, 0.6)), 2),
                          contrast=round(float(np.clip((200 - (hi - lo)) / 250, 0.05, 0.5)), 2),
                          sensitivity=1.0,       # OpenCV detector: finds more scratches at no PSNR cost (30 synthetic cases)
                          white_balance=cast > 12, sharpen=0.15 if noise < 8 else 0.0)
    why = [f"Engine: {ENGINES[engine]['label']}", f"Noise removal {opts.denoise:.2f} (measured noise {noise:.1f})",
           f"Contrast recovery {opts.contrast:.2f} (tonal range {hi - lo:.0f} of 255)",
           "Colour cast correction on" if opts.white_balance else "No strong colour cast, so colours are left alone"]
    return opts, why


def stages_for(opts: RestoreOptions, extras: Extras, packing: bool = False) -> List[str]:
    out = ["scratches"] if opts.remove_damage and opts.engine != "enhance_only" else []
    out.append("restoring")
    out += ["colorizing"] * extras.colorize + ["faces"] * extras.faces + ["upscaling"] * (extras.upscale > 1)
    return out + ["packing"] * packing


def run_restore(ctx: Context, svc: RestorationService, enh: Enhancers, img: np.ndarray, opts: RestoreOptions,
                extras: Extras, mask: Optional[np.ndarray] = None):
    """Restore, then colour, faces and upscaling. Returns (before, after, mask, steps, notes)."""
    def restoring(f: float, message: str):
        if f < 0.35 and "scratches" in ctx.plan:
            ctx.stage("scratches", f / 0.35, message)
        elif f < 1.0:                    # the service's own "Done" is not the end of our job
            ctx.stage("restoring", max(0.0, (f - 0.35) / 0.65), message)

    res = svc.restore(img, opts, progress=restoring, original_size=(img.shape[1], img.shape[0]), mask_override=mask)
    out, steps, notes = res.restored, list(res.steps), list(res.notes)
    ctx.check()
    if extras.colorize:
        out = enh.colorize(out, lambda f, m: ctx.stage("colorizing", f, m))
        steps.append("Colorization (DDColor)")
        notes.append("The colours are the model's guess, not the original ones.")
    if extras.faces:
        out, n = enh.restore_faces(out, lambda f, m: ctx.stage("faces", f, m))
        steps.append(f"Face restoration (GFPGAN): {n} face{'' if n == 1 else 's'}")
        notes.append("Faces were partly redrawn by a model and may not match the person exactly." if n
                     else "No faces were found, so face restoration changed nothing.")
    if extras.upscale > 1:
        out = enh.upscale(out, extras.upscale, lambda f, m: ctx.stage("upscaling", f, m))
        steps.append(f"Upscaled {extras.upscale}x (Real-ESRGAN)")
        notes.append("Upscaling invents plausible texture; it does not recover lost detail.")
    return res.original, out, res.mask, steps, notes


def restore_job(ctx: Context, svc, enh, img, opts, extras, mask, why):
    ctx.set_plan(stages_for(opts, extras, packing=True))
    before, after, used, steps, notes = run_restore(ctx, svc, enh, img, opts, extras, mask)
    ctx.stage("packing")
    images = {"before": encode_image(before), "after": encode_image(after)}
    if used is not None:
        images["mask"] = encode_image(used * 255)
    result = dict(width=after.shape[1], height=after.shape[0], steps=why + steps, notes=notes, options=asdict(opts),
                  mask_percent=None if used is None else round(100 * float(used.mean()), 1))
    return result, images


def compare_job(ctx: Context, svc, img, engines: List[str], opts: RestoreOptions, mask):
    shared = replace(opts, max_side=shared_max_side(engines, opts), upscale_back=False, engine=engines[0])
    ctx.set_plan(["scratches"] * shared.remove_damage + ["restoring", "packing"])
    if shared.remove_damage:
        ctx.stage("scratches")
        if mask is None:                 # found here, not in compare(), so that it is its own visible stage
            mask, _how = svc.damage_mask(working_image(img, shared)[0], shared)
    ctx.stage("restoring")
    outcomes = svc.compare(img, engines, shared, mask=mask, progress=lambda f, m: ctx.stage("restoring", f, m))
    ctx.stage("packing")
    rows, images = [], {}
    for engine, o in outcomes.items():
        row = dict(engine=engine, label=ENGINES[engine]["label"])
        if "result" in o:
            images.setdefault("before", encode_image(o["result"].original))
            images[engine] = encode_image(o["result"].restored)
            row.update(seconds=round(o["result"].seconds, 2), notes=o["result"].notes)
        else:
            row["error"] = o["error"]
        rows.append(row)
    return dict(engines=rows), images


def batch_job(ctx: Context, svc, enh, files: List[Tuple[str, np.ndarray]], opts: Optional[RestoreOptions],
              extras: Extras, fmt: str, quality: int):
    """opts=None: one-click settings chosen for each photo. One failed photo does not stop the rest."""
    names = unique_names([n for n, _ in files], fmt)
    rows, entries = [], []
    for i, ((_, load), out_name) in enumerate(zip(files, names)):
        row = dict(index=i, status="done", detail="", output=out_name)
        try:
            ctx.check()
            img = load()
            o = opts or auto_options(img, svc.engine_status())[0]
            ctx.set_plan(stages_for(o, extras), i, len(files), item=i, total=len(files), rows=list(rows))
            _, after, *_ = run_restore(ctx, svc, enh, img, o, extras)
            entries.append((out_name, encode_image(after, fmt, quality)))
        except SAFE_ERRORS as exc:
            row.update(status="failed", detail=str(exc), output="")
        except Exception as exc:         # one broken photo must never end the batch
            logger.exception("Batch item %d failed unexpectedly", i + 1)
            row.update(status="failed", detail=f"Unexpected problem ({type(exc).__name__})", output="")
        rows.append(row)
    if not entries:
        raise RestorationError("None of the photos could be restored. " + (rows[0]["detail"] if rows else ""))
    logger.info("Batch finished: %d restored, %d failed", len(entries), len(rows) - len(entries))
    return dict(rows=rows), {"zip": make_zip(entries)}
