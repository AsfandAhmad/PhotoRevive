"""Request bodies. Every number has a range; unknown fields are rejected."""
import logging
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.restoration_service import ENGINES, MAX_BATCH_FILES, RestoreOptions

logger = logging.getLogger(__name__)
Id = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Options(Strict):
    """Same fields, defaults and limits as RestoreOptions / SETTINGS_SCHEMA."""
    engine: Literal[tuple(ENGINES)] = "classical"
    remove_damage: bool = True
    damage_source: Literal["auto", "classical"] = "auto"
    detector_threshold: float = Field(0.3, ge=0.05, le=0.95)
    sensitivity: float = Field(0.5, ge=0, le=1)
    denoise: float = Field(0.3, ge=0, le=1)
    white_balance: bool = True
    contrast: float = Field(0.2, ge=0, le=1)
    brightness: int = Field(0, ge=-50, le=50)
    saturation: float = Field(1.0, ge=0.5, le=2)
    sharpen: float = Field(0.15, ge=0, le=1)
    strength: float = Field(1.0, ge=0, le=1)
    max_side: int = Field(1600, ge=256, le=1600)
    upscale_back: bool = False

    def build(self) -> RestoreOptions:
        return RestoreOptions(**self.model_dump())


class Transform(Strict):
    quarter_turns: int = Field(0, ge=0, le=3)
    flip_h: bool = False
    flip_v: bool = False
    keep_x: List[int] = Field([0, 100], min_length=2, max_length=2)
    keep_y: List[int] = Field([0, 100], min_length=2, max_length=2)


class ExtraToggles(Strict):
    colorize: bool = False
    faces: bool = False
    upscale: Literal[1, 2, 4] = 1


class PhotoRequest(Strict):
    upload_id: str = Id
    transform: Transform = Transform()
    auto: bool = False                   # True: choose the settings from the photo and ignore `options`
    options: Options = Options()


class RestoreRequest(PhotoRequest):
    extras: ExtraToggles = ExtraToggles()
    mask: Optional[str] = Field(None, max_length=12_000_000)     # PNG data URL, white = damage


class CompareRequest(PhotoRequest):
    engines: List[Literal[tuple(ENGINES)]] = Field(min_length=2, max_length=len(ENGINES))

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.engines)) != len(self.engines):
            raise ValueError("Each engine can be chosen once.")
        return self


class BatchRequest(Strict):
    upload_ids: List[str] = Field(min_length=1, max_length=MAX_BATCH_FILES)
    auto: bool = True
    options: Options = Options()
    extras: ExtraToggles = ExtraToggles()
    format: Literal["PNG", "JPEG"] = "JPEG"
    quality: int = Field(95, ge=70, le=100)


class ScanRequest(Strict):
    upload_id: str = Id
    corners: Optional[List[List[float]]] = Field(None, min_length=4, max_length=4)     # shares of width / height, 0..1
    auto_crop: bool = True
    straighten: bool = True
    remove_glare: bool = True

    @model_validator(mode="after")
    def corners_are_points(self):
        if self.corners and any(len(p) != 2 or not all(0 <= v <= 1 for v in p) for p in self.corners):
            raise ValueError("Corners must be four points inside the picture.")
        return self


class FeedbackRequest(Strict):
    vote: Literal["up", "down"]
