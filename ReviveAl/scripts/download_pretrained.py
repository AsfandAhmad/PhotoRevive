"""Download the optional third-party models used by the web app into checkpoints/pretrained/.

    python scripts/download_pretrained.py            # all models
    python scripts/download_pretrained.py upscale    # one feature: faces, upscale or colorize

Every file is checked against a pinned SHA-256 before it is moved into place. Licences: docs/MODEL_LICENSES.md
(face restoration has non-commercial components).
"""
import argparse
import hashlib
import logging
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.enhancers import FEATURES, WEIGHTS, weight_path  # noqa: E402
from src.logging_config import setup_logging  # noqa: E402

logger = logging.getLogger(__name__)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(key: str) -> bool:
    spec, dest = WEIGHTS[key], weight_path(key)
    if dest.exists() and sha256(dest) == spec["sha256"]:
        logger.info("%s: already present", spec["file"])
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    logger.info("%s: downloading", spec["file"])
    with urllib.request.urlopen(spec["url"], timeout=60) as r, open(part, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    got = sha256(part)
    if got != spec["sha256"]:
        part.unlink()
        logger.error("%s: checksum mismatch (got %s); file discarded", spec["file"], got)
        return False
    part.replace(dest)
    logger.info("%s: saved (%.0f MB)", spec["file"], dest.stat().st_size / 1e6)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("features", nargs="*", help="any of: " + ", ".join(FEATURES))
    args = ap.parse_args()
    if bad := set(args.features) - set(FEATURES):
        ap.error("unknown feature: " + ", ".join(sorted(bad)))
    setup_logging("download_pretrained")
    keys = [k for f in (args.features or FEATURES) for k in FEATURES[f]["needs"]]
    return 0 if all([fetch(k) for k in keys]) else 1


if __name__ == "__main__":
    sys.exit(main())
