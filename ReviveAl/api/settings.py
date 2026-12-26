"""API settings, all overridable with environment variables (defaults suit one machine)."""
import logging
import os
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent


def _num(variable: str, default: int) -> int:
    raw = os.environ.get(variable, "")
    try:
        value = int(raw) if raw else default
    except ValueError:
        logger.warning("%s is not a whole number; using %d", variable, default)
        return default
    return value if value > 0 else default


@dataclass
class Settings:
    ttl_seconds: int = 3600              # uploads and results are deleted this long after they were created
    sweep_seconds: int = 30
    max_store_mb: int = 1024             # total memory for uploads + results
    max_body_mb: int = 26                # one request; the 25 MB photo limit is checked separately
    uploads_per_minute: int = 60
    jobs_per_minute: int = 20
    tools_per_minute: int = 60           # masks and scans
    feedback_per_minute: int = 20
    max_queue: int = 20
    max_jobs_per_client: int = 3
    data_dir: Path = ROOT / "data"
    web_dir: Path = ROOT / "web" / "dist"

    @classmethod
    def from_env(cls) -> "Settings":
        s = cls()
        for field in ("ttl_seconds", "max_store_mb", "uploads_per_minute", "jobs_per_minute", "tools_per_minute",
                      "feedback_per_minute", "max_queue", "max_jobs_per_client"):
            setattr(s, field, _num("PHOTOREVIVE_" + field.upper(), getattr(s, field)))
        if os.environ.get("PHOTOREVIVE_DATA_DIR"):
            s.data_dir = Path(os.environ["PHOTOREVIVE_DATA_DIR"])
        return s
