"""PhotoRevive web API: a thin FastAPI layer over src.restoration_service, plus the built web app.

    uvicorn api.main:app --host 127.0.0.1 --port 8000

Privacy: photos live in memory only and are deleted after one hour. File names, image content and client addresses
are never logged (start uvicorn with --no-access-log).
"""
import asyncio
import base64
import binascii
import contextlib
import io
import json
import logging
import threading
import time
from dataclasses import asdict
from typing import Optional

import numpy as np
from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from PIL import Image, UnidentifiedImageError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.formparsers import MultiPartParser

from api import pipeline
from api.jobs import JobManager, QueueFull
from api.schemas import (BatchRequest, CompareRequest, ExtraToggles, FeedbackRequest, PhotoRequest, RestoreRequest,
                         ScanRequest)
from api.settings import ROOT, Settings
from api.store import RateLimiter, Store, StoreFull
from src import scan
from src.enhancers import Enhancers
from src.logging_config import log_startup, setup_logging
from src.restoration_service import (MAX_BATCH_FILES, MAX_FILE_MB, ImageValidationError, RestorationService,
                                     decode_mask, encode_image, error_advice, fit_image, safe_stem, transform_image,
                                     validate_upload, working_image)

logger = logging.getLogger(__name__)
FORMATS = ("JPEG", "MPO", "PNG", "WEBP", "BMP", "TIFF", "GIF", "AVIF", "HEIF", "JPEG2000")
PREVIEW_SIDE = 1600
Image.init()                             # register every format now; Pillow otherwise does it on first use
CSP = ("default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self'; connect-src 'self'; worker-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def advice_for(message: str) -> str:
    text = error_advice(message)
    if "logs/" in text or "checkpoints/" in text:       # server details do not help someone in a browser
        return "Try again, or choose another engine or a smaller working size."
    return text


class BodyLimit:
    """Stops reading a request once it passes the size limit, whatever Content-Length says."""

    def __init__(self, app, max_bytes: int):
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        length = dict(scope["headers"]).get(b"content-length", b"0")
        if length.isdigit() and int(length) > self.max_bytes:
            return await JSONResponse(error_body(f"The file is larger than {MAX_FILE_MB} MB."), 413)(scope, receive, send)
        seen = 0

        async def limited():
            nonlocal seen
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > self.max_bytes:
                raise StarletteHTTPException(413, f"The file is larger than {MAX_FILE_MB} MB.")
            return message

        await self.app(scope, limited, send)


def error_body(message: str) -> dict:
    return {"error": {"message": message, "advice": advice_for(message)}}


def create_app(settings: Optional[Settings] = None, service: Optional[RestorationService] = None,
               enhancers: Optional[Enhancers] = None) -> FastAPI:
    cfg = settings or Settings.from_env()
    limit = cfg.max_store_mb * 1024 * 1024
    store = Store(cfg.ttl_seconds, limit // 2)
    jobs = JobManager(cfg.ttl_seconds, cfg.max_queue, cfg.max_jobs_per_client, limit // 2, pipeline.SAFE_ERRORS)
    limiter = RateLimiter()
    svc = service or RestorationService()
    enh = enhancers or Enhancers(svc.device)
    feedback_lock = threading.Lock()

    def sweep():
        store.sweep()
        jobs.sweep()
        limiter.sweep()

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        async def loop():
            while True:
                await asyncio.sleep(cfg.sweep_seconds)
                try:
                    sweep()
                except Exception:        # deletion must keep running
                    logger.exception("Cleanup failed; trying again")
        task = asyncio.create_task(loop())
        yield
        task.cancel()

    app = FastAPI(title="PhotoRevive", version="1.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store, app.state.jobs, app.state.limiter, app.state.sweep = store, jobs, limiter, sweep
    MultiPartParser.spool_max_size = cfg.max_body_mb * 1024 * 1024 + 1     # uploads never spill into a temporary file
    app.add_middleware(BodyLimit, max_bytes=cfg.max_body_mb * 1024 * 1024)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                                 "X-Frame-Options": "DENY", "Content-Security-Policy": CSP,
                                 "Permissions-Policy": "camera=(self), microphone=(), geolocation=()"})
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # -- errors: always {"error": {"message", "advice"}}
    @app.exception_handler(StarletteHTTPException)
    async def http_error(_request, exc):
        return JSONResponse(error_body(str(exc.detail)), exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def bad_request(_request, exc):
        where = ".".join(str(p) for p in exc.errors()[0]["loc"][1:]) if exc.errors() else ""
        return JSONResponse(error_body(f"The request is not valid{f' ({where})' if where else ''}."), 422)

    @app.exception_handler(StoreFull)
    @app.exception_handler(QueueFull)
    async def busy(_request, exc):
        return JSONResponse(error_body(str(exc)), 503, headers={"Retry-After": "30"})

    for kind in pipeline.SAFE_ERRORS:
        @app.exception_handler(kind)
        async def not_usable(_request, exc):
            return JSONResponse(error_body(str(exc)), 400)

    @app.exception_handler(Exception)
    async def crashed(_request, exc):
        logger.error("Unhandled API error: %s", type(exc).__name__)
        return JSONResponse(error_body("Something went wrong on the server."), 500)

    # -- helpers
    def client_of(request: Request) -> str:
        return request.client.host if request.client else "unknown"

    def throttle(request: Request, action: str, per_minute: int):
        wait = limiter.check(client_of(request), action, per_minute)
        if wait:
            raise HTTPException(429, f"Too many requests. Please wait {int(wait) + 1} seconds.",
                                headers={"Retry-After": str(int(wait) + 1)})

    def need_upload(upload_id: str):
        blob = store.get(upload_id)
        if blob is None:
            raise HTTPException(404, "This photo is no longer on the server. Photos are deleted after one hour; "
                                     "please add it again.")
        return blob

    def need_job(job_id: str):
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "This result is no longer on the server. Results are deleted after one hour.")
        return job

    def load_photo(req: PhotoRequest):
        """Decoded and transformed photo plus the options that will really be used."""
        t = req.transform
        img = transform_image(validate_upload("", need_upload(req.upload_id).data)[0], t.quarter_turns, t.flip_h, t.flip_v,
                              tuple(t.keep_x), tuple(t.keep_y))
        opts, why = pipeline.auto_options(img, svc.engine_status()) if req.auto else (req.options.build(), [])
        return img, opts, why

    def need_features(extras: ExtraToggles):
        status = enh.status()
        for key, on in (("colorize", extras.colorize), ("faces", extras.faces), ("upscale", extras.upscale > 1)):
            if on and not status[key]["available"]:
                raise HTTPException(409, f"{status[key]['label']} is not installed on this server.")

    def need_engines(*engines: str):
        status = svc.engine_status()
        for e in engines:
            if not status[e]["available"]:
                raise HTTPException(409, f"The engine '{status[e]['label']}' is not installed on this server.")

    def keep(img: np.ndarray, name: str, created: Optional[float] = None) -> dict:
        key = store.put(encode_image(img), name, dict(width=img.shape[1], height=img.shape[0]), created)
        return dict(id=key, width=img.shape[1], height=img.shape[0], expires_in=cfg.ttl_seconds)

    def as_url(img: np.ndarray, fmt: str) -> str:
        return f"data:image/{fmt.lower()};base64," + base64.b64encode(encode_image(img, fmt, 90)).decode()

    # -- information
    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/config")
    def config():
        """Only what this server can really do; engines and features without weights are left out."""
        engines = [dict(id=k, label=v["label"], ai=v["ai"], uses_mask=v["uses_mask"])
                   for k, v in svc.engine_status().items() if v["available"]]
        return dict(engines=engines, features={k: v["available"] for k, v in enh.status().items()},
                    ai_detector=svc.detector_available(), device=svc.device,
                    limits=dict(file_mb=MAX_FILE_MB, batch=MAX_BATCH_FILES, ttl_minutes=cfg.ttl_seconds // 60))

    @app.get("/api/results")
    def results():
        return json.loads((ROOT / "configs" / "published_results.json").read_text(encoding="utf-8"))

    # -- photos
    @app.post("/api/uploads", status_code=201)
    def upload(request: Request, file: UploadFile = File(...)):
        throttle(request, "upload", cfg.uploads_per_minute)
        data = file.file.read(MAX_FILE_MB * 1024 * 1024 + 1)
        allowed = [f for f in FORMATS if f in Image.OPEN]        # HEIF exists only with pillow-heif installed
        if data:                         # restrict the type before anything is decoded
            try:
                with Image.open(io.BytesIO(data), formats=allowed):
                    pass
            except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
                raise ImageValidationError("This is not an image file I can read. Use JPEG, PNG, WEBP, TIFF, BMP, GIF, "
                                           "AVIF" + (" or HEIC." if "HEIF" in allowed else ".")) from None
        img, _info = validate_upload(file.filename or "", data)
        return keep(img, file.filename or "photo")

    @app.get("/api/uploads/{upload_id}/preview")
    def preview(upload_id: str):
        img, _ = fit_image(validate_upload("", need_upload(upload_id).data)[0], PREVIEW_SIDE)
        return Response(encode_image(img, "JPEG", 90), media_type="image/jpeg")

    @app.delete("/api/uploads/{upload_id}", status_code=204)
    def delete_upload(upload_id: str):
        store.delete(upload_id)

    @app.post("/api/mask")
    def mask(request: Request, req: PhotoRequest):
        """The automatic damage mask and the photo at working size, for the brush editor."""
        throttle(request, "tools", cfg.tools_per_minute)
        img, opts, _ = load_photo(req)
        need_engines(opts.engine)
        work, _ = working_image(img, opts)
        found, how = svc.damage_mask(work, opts)
        return dict(width=work.shape[1], height=work.shape[0], image=as_url(work, "JPEG"),
                    mask=as_url(found * 255, "PNG"), detector=how)

    # -- scan
    @app.post("/api/scan/detect")
    def scan_detect(request: Request, req: ScanRequest):
        throttle(request, "tools", cfg.tools_per_minute)
        img, _ = validate_upload("", need_upload(req.upload_id).data)
        found = scan.find_print(img)
        size = np.array([img.shape[1], img.shape[0]], np.float32)
        return dict(corners=None if found is None else np.clip(found / size, 0, 1).round(4).tolist())

    @app.post("/api/scan", status_code=201)
    def scan_photo(request: Request, req: ScanRequest):
        """Creates a new, flattened photo. It expires together with the picture it came from."""
        throttle(request, "tools", cfg.tools_per_minute)
        blob = need_upload(req.upload_id)
        img, _ = validate_upload("", blob.data)
        notes = []
        if req.auto_crop or req.straighten:
            size = np.array([img.shape[1], img.shape[0]], np.float32)
            corners = np.array(req.corners, np.float32) * size if req.corners else scan.find_print(img)
            if corners is None:
                notes.append("The edges of the print were not found, so the picture was not cropped or straightened.")
            else:
                img = scan.flatten(img, corners, req.auto_crop, req.straighten)
        if req.remove_glare:
            img, share = scan.reduce_glare(img)
            notes.append(f"Glare filled in on {100 * share:.1f}% of the picture. What was behind it is a guess."
                         if share else "No small reflections were found.")
        if min(img.shape[:2]) < 32:
            raise ImageValidationError("The selected area is too small. Move the corners further apart.")
        return dict(keep(img, blob.name, blob.created), notes=notes)

    # -- jobs
    def started(job):
        return JSONResponse(dict(job_id=job.id), 202)

    @app.post("/api/jobs/restore")
    def start_restore(request: Request, req: RestoreRequest):
        throttle(request, "job", cfg.jobs_per_minute)
        need_features(req.extras)
        img, opts, why = load_photo(req)
        need_engines(opts.engine)
        edited = None
        if req.mask and opts.remove_damage and opts.engine != "enhance_only":
            prefix = "data:image/png;base64,"
            try:
                if not req.mask.startswith(prefix):
                    raise ValueError
                raw = base64.b64decode(req.mask[len(prefix):], validate=True)
            except (ValueError, binascii.Error):
                raise ImageValidationError("The edited mask could not be read.") from None
            edited = decode_mask(raw, working_image(img, opts)[0].shape[:2])
        extras = pipeline.Extras(**req.extras.model_dump())
        job = jobs.submit("restore", client_of(request),
                          lambda ctx: pipeline.restore_job(ctx, svc, enh, img, opts, extras, edited, why),
                          need_upload(req.upload_id).name,
                          dict(kind="restore", auto=req.auto, engine=opts.engine, **asdict(extras)))
        return started(job)

    @app.post("/api/jobs/compare")
    def start_compare(request: Request, req: CompareRequest):
        throttle(request, "job", cfg.jobs_per_minute)
        need_engines(*req.engines)
        img, opts, _ = load_photo(req)
        job = jobs.submit("compare", client_of(request),
                          lambda ctx: pipeline.compare_job(ctx, svc, img, list(req.engines), opts, None),
                          need_upload(req.upload_id).name, dict(kind="compare", engines=list(req.engines)))
        return started(job)

    @app.post("/api/jobs/batch")
    def start_batch(request: Request, req: BatchRequest):
        throttle(request, "job", cfg.jobs_per_minute)
        need_features(req.extras)
        if not req.auto:
            need_engines(req.options.engine)
        blobs = [need_upload(i) for i in req.upload_ids]
        files = [(b.name, lambda b=b: validate_upload("", b.data)[0]) for b in blobs]     # decoded one at a time
        extras = pipeline.Extras(**req.extras.model_dump())
        job = jobs.submit("batch", client_of(request),
                          lambda ctx: pipeline.batch_job(ctx, svc, enh, files, None if req.auto else req.options.build(),
                                                         extras, req.format, req.quality),
                          feedback_info=dict(kind="batch", auto=req.auto, **asdict(extras)))
        return started(job)

    @app.get("/api/jobs/{job_id}")
    def job_state(job_id: str):
        job = need_job(job_id)
        last = job.events[-1]
        return dict(last, kind=job.kind, result=job.result, images=sorted(job.images), feedback=job.feedback,
                    advice=advice_for(last["message"]) if job.state == "error" else "")

    @app.get("/api/jobs/{job_id}/events")
    async def job_events(request: Request, job_id: str):
        job = need_job(job_id)
        last_id = request.headers.get("last-event-id", "")

        async def stream():
            sent, quiet = (int(last_id) if last_id.isdigit() else 0), time.monotonic()
            while True:
                new = job.events[sent:]
                for event in new:
                    body = dict(event, advice=advice_for(event["message"])) if event["state"] == "error" else event
                    yield f"id: {event['seq']}\nevent: progress\ndata: {json.dumps(body)}\n\n"
                    sent, quiet = event["seq"], time.monotonic()
                if job.finished and sent >= len(job.events):
                    return
                if time.monotonic() - quiet > 15:
                    yield ": still working\n\n"
                    quiet = time.monotonic()
                await asyncio.sleep(0.08)

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})

    @app.post("/api/jobs/{job_id}/cancel", status_code=204)
    def cancel(job_id: str):
        jobs.cancel(need_job(job_id))

    @app.delete("/api/jobs/{job_id}", status_code=204)
    def delete_job(job_id: str):
        jobs.delete(job_id)

    @app.get("/api/jobs/{job_id}/images/{image}")
    def job_image(job_id: str, image: str, format: str = "PNG", quality: int = 95, download: bool = False,
                  preview: bool = False):
        job = need_job(job_id)
        data = job.images.get(image)
        if data is None:
            raise HTTPException(404, "This result is not available.")
        if image == "zip":
            return Response(data, media_type="application/zip",
                            headers={"Content-Disposition": 'attachment; filename="photorevive_batch.zip"'})
        fmt = "JPEG" if preview or format.upper() in ("JPEG", "JPG") else "PNG"
        if fmt == "JPEG":
            with Image.open(io.BytesIO(data)) as im:
                arr = np.asarray(im.convert("RGB"))
            data = encode_image(fit_image(arr, PREVIEW_SIDE)[0] if preview else arr, "JPEG", min(max(quality, 70), 100))
        headers = {}
        if download:
            suffix = "restored" if image == "after" else image
            headers["Content-Disposition"] = (f'attachment; filename="{safe_stem(job.name)}_{suffix}.'
                                              f'{"jpg" if fmt == "JPEG" else "png"}"')
        return Response(data, media_type=f"image/{fmt.lower()}", headers=headers)

    @app.post("/api/jobs/{job_id}/feedback", status_code=204)
    def feedback(request: Request, job_id: str, req: FeedbackRequest):
        """Keeps the vote and the settings used. No photo, file name, address or job id."""
        throttle(request, "feedback", cfg.feedback_per_minute)
        job = need_job(job_id)
        if job.state != "done":
            raise HTTPException(409, "Feedback can be given once the result is ready.")
        with feedback_lock:
            if job.feedback:
                raise HTTPException(409, "You already rated this result. Thank you!")
            cfg.data_dir.mkdir(parents=True, exist_ok=True)
            with open(cfg.data_dir / "feedback.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(dict(date=time.strftime("%Y-%m-%d"), vote=req.vote, **job.feedback_info)) + "\n")
            job.feedback = req.vote

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "DELETE"], include_in_schema=False)
    def unknown(rest: str):
        raise HTTPException(404, "There is nothing at this address.")

    # -- the built web app
    web = cfg.web_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        target = (web / path).resolve()
        if path and target.is_file() and target.is_relative_to(web):
            forever = path.startswith("assets/")       # file names there contain a content hash
            return FileResponse(target, headers={"Cache-Control": "public, max-age=31536000, immutable" if forever
                                                 else "no-cache"})
        if not (web / "index.html").is_file():
            raise HTTPException(404, "The web app is not built yet. Run: cd web && npm ci && npm run build")
        if path.startswith("assets/"):
            raise HTTPException(404, "There is nothing at this address.")
        return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})

    return app


def main() -> FastAPI:
    """Entry point for uvicorn (api.main:app)."""
    setup_logging("api")
    log_startup(logger, "web API")
    return create_app()


def __getattr__(name: str):              # `app` is built on first use, so tests can import this module cheaply
    if name == "app":
        globals()["app"] = main()
        return globals()["app"]
    raise AttributeError(name)
