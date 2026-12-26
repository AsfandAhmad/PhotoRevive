"""Optional third-party enhancement models for the web app: faces (GFPGAN), upscaling (Real-ESRGAN), colour (DDColor).

These are pretrained models by other authors, not part of the project's own research models. A feature is only
offered when its weights are present in checkpoints/pretrained/ (scripts/download_pretrained.py).
Licences and limits: docs/MODEL_LICENSES.md. All functions take and return HxWx3 uint8 RGB.
"""
import logging
import threading
from pathlib import Path
from typing import Callable, Dict, Optional, Tuple

import cv2
import numpy as np

from src.train.common import ckpt_path
from src.utils import load_config

logger = logging.getLogger(__name__)
Progress = Callable[[float, str], None]

WEIGHTS: Dict[str, dict] = {
    "gfpgan": {"file": "GFPGANv1.4.pth",
               "url": "https://github.com/TencentARC/GFPGAN/releases/download/v1.3.4/GFPGANv1.4.pth",
               "sha256": "e2cd4703ab14f4d01fd1383a8a8b266f9a5833dacee8e6a79d3bf21a1b6be5ad"},
    "yunet": {"file": "face_detection_yunet_2023mar.onnx",
              "url": "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
              "sha256": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"},
    "realesrgan": {"file": "realesr-general-x4v3.pth",
                   "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth",
                   "sha256": "8dc7edb9ac80ccdc30c3a5dca6616509367f05fbc184ad95b731f05bece96292"},
    "ddcolor": {"file": "ddcolor_paper_tiny.bin",
                "url": "https://huggingface.co/piddnad/ddcolor_paper_tiny/resolve/main/pytorch_model.bin",
                "sha256": "8a1277bc90a1bfbb6d2d83933a9a6bc821931879ca93e26e4fcec12165d41fce"},
}
FEATURES: Dict[str, dict] = {
    "faces": {"label": "Face restoration (GFPGAN)", "needs": ["gfpgan", "yunet"]},
    "upscale": {"label": "Upscaling (Real-ESRGAN)", "needs": ["realesrgan"]},
    "colorize": {"label": "Colorization (DDColor)", "needs": ["ddcolor"]},
}
FACE_SIZE = 512
MAX_FACES = 20
FACE_STRENGTH = 0.8                # share of the generated face in the blend; the rest is the original
MAX_UPSCALED_PIXELS = 40_000_000
TILE, TILE_PAD = 192, 12
COLOR_AMOUNT = 0.8                 # the colour model tends to oversaturate; 1.0 is its raw output
# Standard 5-point FFHQ alignment at 512 px: eyes, nose, mouth corners (left to right in the picture)
FACE_TEMPLATE = np.array([[192.98, 239.95], [318.90, 240.19], [256.63, 314.02], [201.26, 371.41], [313.09, 371.15]],
                         np.float32)


class EnhancerError(RuntimeError):
    """An enhancement step failed; the message is safe to show to the user."""


def weight_path(key: str, cfg: Optional[dict] = None) -> Path:
    return ckpt_path("pretrained", cfg or load_config()) / WEIGHTS[key]["file"]


class Enhancers:
    """Lazily loaded third-party models. Create one per process."""

    def __init__(self, device: str = "cpu", cfg: Optional[dict] = None):
        self.device = device
        self.cfg = cfg or load_config()
        self._models: Dict[str, object] = {}
        self._lock = threading.RLock()

    def status(self) -> Dict[str, dict]:
        out = {}
        for key, spec in FEATURES.items():
            missing = [WEIGHTS[n]["file"] for n in spec["needs"] if not weight_path(n, self.cfg).exists()]
            out[key] = {"label": spec["label"], "available": not missing, "missing": missing}
        return out

    def _require(self, feature: str):
        st = self.status()[feature]
        if not st["available"]:
            raise EnhancerError(f"{st['label']} is not installed on this server (missing: {', '.join(st['missing'])}).")

    # -- loading
    def _spandrel(self, key: str):
        with self._lock:
            if key not in self._models:
                import torch
                from spandrel import ModelLoader
                state = torch.load(weight_path(key, self.cfg), map_location="cpu", weights_only=True)
                self._models[key] = ModelLoader(device=self.device).load_from_state_dict(state).eval()
                logger.info("Enhancer %s loaded on %s", key, self.device)
            return self._models[key]

    def _ddcolor(self):
        with self._lock:
            if "ddcolor" not in self._models:
                import torch
                from third_party.ddcolor import DDColor
                net = DDColor(encoder_name="convnext-t", decoder_name="MultiScaleColorDecoder", input_size=[512, 512],
                              num_output_channels=2, last_norm="Spectral", do_normalize=False, num_queries=100,
                              num_scales=3, dec_layers=9)
                state = torch.load(weight_path("ddcolor", self.cfg), map_location="cpu", weights_only=True)
                missing, _extra = net.load_state_dict(state.get("params", state), strict=False)
                missing = [k for k in missing if k not in ("mean", "std")]  # constants, set by the constructor
                if missing:
                    raise EnhancerError("The colorization weights do not match the model.")
                self._models["ddcolor"] = net.to(self.device).eval()
                logger.info("Enhancer ddcolor loaded on %s", self.device)
            return self._models["ddcolor"]

    def _forward(self, model, img: np.ndarray) -> np.ndarray:
        """float RGB [0,1] HxWx3 through a network that maps images to images."""
        import torch
        x = torch.from_numpy(np.ascontiguousarray(img.transpose(2, 0, 1))[None]).float().to(self.device)
        with torch.inference_mode():
            y = model(x)
        return y[0].float().clamp(0, 1).cpu().numpy().transpose(1, 2, 0)

    # -- faces
    def detect_faces(self, img: np.ndarray) -> np.ndarray:
        """Nx5x2 landmarks, largest face first."""
        self._require("faces")
        h, w = img.shape[:2]
        s = min(1.0, 1280 / max(h, w))       # the detector is most reliable below this size
        small = cv2.resize(img, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA) if s < 1 else img
        det = cv2.FaceDetectorYN.create(str(weight_path("yunet", self.cfg)), "", (small.shape[1], small.shape[0]), 0.7, 0.3, 500)
        _, found = det.detect(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
        if found is None or not len(found):
            return np.zeros((0, 5, 2), np.float32)
        found = found[np.argsort(-(found[:, 2] * found[:, 3]))][:MAX_FACES]
        return (found[:, 4:14].reshape(-1, 5, 2) / s).astype(np.float32)

    def restore_faces(self, img: np.ndarray, progress: Optional[Progress] = None,
                      strength: float = FACE_STRENGTH) -> Tuple[np.ndarray, int]:
        """Returns (image, number of faces processed)."""
        cb = progress or (lambda f, m: None)
        cb(0.0, "Looking for faces")
        faces = self.detect_faces(img)
        if not len(faces):
            cb(1.0, "No faces found")
            return img, 0
        model = self._spandrel("gfpgan")
        out = img.astype(np.float32)
        h, w = img.shape[:2]
        soft = np.zeros((FACE_SIZE, FACE_SIZE), np.float32)
        cv2.ellipse(soft, (256, 270), (190, 225), 0, 0, 360, 1.0, -1)
        soft = cv2.GaussianBlur(soft, (0, 0), 22)
        done = 0
        for i, pts in enumerate(faces):
            cb(i / len(faces), f"Face {i + 1} of {len(faces)}")
            m, _ = cv2.estimateAffinePartial2D(pts, FACE_TEMPLATE, method=cv2.LMEDS)
            if m is None:
                logger.warning("Face %d skipped: alignment failed", i + 1)
                continue
            crop = cv2.warpAffine(img, m, (FACE_SIZE, FACE_SIZE), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            face = self._forward(model, crop.astype(np.float32) / 255.0) * 255.0
            inv = cv2.invertAffineTransform(m)
            back = cv2.warpAffine(face, inv, (w, h), flags=cv2.INTER_AREA)
            alpha = cv2.warpAffine(soft, inv, (w, h), flags=cv2.INTER_LINEAR)[..., None] * float(np.clip(strength, 0, 1))
            out = out * (1 - alpha) + back * alpha
            done += 1
        cb(1.0, "Faces done")
        return np.clip(out + 0.5, 0, 255).astype(np.uint8), done

    # -- upscaling
    def upscale(self, img: np.ndarray, scale: int = 2, progress: Optional[Progress] = None) -> np.ndarray:
        """2x or 4x. The network is a 4x model; for 2x each tile is reduced again."""
        self._require("upscale")
        if scale not in (2, 4):
            raise EnhancerError("The upscaling factor must be 2 or 4.")
        cb = progress or (lambda f, m: None)
        h, w = img.shape[:2]
        if h * w * scale * scale > MAX_UPSCALED_PIXELS:
            raise EnhancerError(f"The upscaled photo would be larger than {MAX_UPSCALED_PIXELS // 1_000_000} megapixels. "
                                "Choose 2x or a smaller working size.")
        cb(0.0, "Loading the upscaling model")
        model = self._spandrel("realesrgan")
        src = img.astype(np.float32) / 255.0
        out = np.empty((h * scale, w * scale, 3), np.uint8)
        tiles = [(y, x) for y in range(0, h, TILE) for x in range(0, w, TILE)]
        for i, (y, x) in enumerate(tiles):
            cb(i / len(tiles), f"Part {i + 1} of {len(tiles)}")
            y1, x1 = min(y + TILE, h), min(x + TILE, w)
            py, px = max(y - TILE_PAD, 0), max(x - TILE_PAD, 0)
            part = src[py:min(y1 + TILE_PAD, h), px:min(x1 + TILE_PAD, w)]
            big = self._forward(model, part)
            if scale == 2:
                big = cv2.resize(big, (part.shape[1] * 2, part.shape[0] * 2), interpolation=cv2.INTER_AREA)
            oy, ox = (y - py) * scale, (x - px) * scale
            th, tw = (y1 - y) * scale, (x1 - x) * scale
            out[y * scale:y1 * scale, x * scale:x1 * scale] = np.clip(big[oy:oy + th, ox:ox + tw] * 255 + 0.5, 0, 255)
        cb(1.0, "Upscaled")
        return out

    # -- colour
    def colorize(self, img: np.ndarray, progress: Optional[Progress] = None) -> np.ndarray:
        """Predict plausible colours; the lightness of the photo is kept."""
        self._require("colorize")
        cb = progress or (lambda f, m: None)
        cb(0.0, "Choosing plausible colours")
        net = self._ddcolor()
        import torch
        lab_l = cv2.cvtColor(img.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)[..., :1]
        small = cv2.resize(lab_l, (512, 512), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(np.dstack([small, np.zeros_like(small), np.zeros_like(small)]), cv2.COLOR_LAB2RGB)
        x = torch.from_numpy(gray.transpose(2, 0, 1)[None]).float().to(self.device)
        with torch.inference_mode():
            ab = net(x)[0].float().cpu().numpy().transpose(1, 2, 0) * COLOR_AMOUNT
        ab = cv2.resize(ab, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
        rgb = cv2.cvtColor(np.concatenate([lab_l, ab], axis=2).astype(np.float32), cv2.COLOR_LAB2RGB)
        cb(1.0, "Colours added")
        return np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)
