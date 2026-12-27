from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Config(StrictModel):
    start_s: float = Field(ge=0)
    end_s: float = Field(gt=0)
    playback_start_s: float | None = Field(default=None, ge=0)
    playback_end_s: float | None = Field(default=None, gt=0)
    side: Literal["left", "right"] = "left"
    visibility: float = Field(default=0.7, ge=0, le=1)
    presence: float = Field(default=0.7, ge=0, le=1)
    smoothing_min_cutoff_hz: float = Field(default=1.5, gt=0)
    smoothing_beta: float = Field(default=40.0, ge=0)
    smoothing_derivative_cutoff_hz: float = Field(default=1.0, gt=0)
    max_landmark_speed: float = Field(default=6.0, gt=0)
    tracking_reset_gap_s: float = Field(default=0.2, gt=0)
    reacquire_distance: float = Field(default=0.06, gt=0)
    min_limb_px: float = Field(default=10, gt=0)
    segment_selection: Literal["manual_preparation", "automatic_full_clip"] = "manual_preparation"
    clip_role: Literal["development", "held_out", "synthetic_test"] = "development"

    @model_validator(mode="after")
    def segment(self):
        limit = 120 if self.segment_selection == "automatic_full_clip" else 15
        if not 0 < self.end_s - self.start_s <= limit:
            raise ValueError("Select a preparation segment longer than 0 and at most 15 seconds.")
        if (self.playback_start_s is None) != (self.playback_end_s is None):
            raise ValueError("Provide both playback bounds.")
        if self.playback_start_s is not None and not (
            self.playback_start_s <= self.start_s < self.end_s <= self.playback_end_s
            and 0 < self.playback_end_s - self.playback_start_s <= 30
        ):
            raise ValueError("Playback must contain preparation and span at most 30 seconds.")
        return self


class Landmark(StrictModel):
    x: float
    y: float
    visibility: float
    presence: float
    tracking_reasons: list[str] = Field(default_factory=list)


class Measurement(StrictModel):
    valid: bool
    flexion_deg: float | None = Field(default=None, ge=0, le=180)
    reasons: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        if self.valid != (self.flexion_deg is not None) or self.valid == bool(self.reasons):
            raise ValueError(
                "Valid measurements need a value and no reasons; withheld ones need reasons."
            )
        return self


class ProjectedMeasurement(StrictModel):
    valid: bool
    value_deg: float | None = Field(default=None, ge=-180, le=180)
    reasons: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        if self.valid != (self.value_deg is not None) or self.valid == bool(self.reasons):
            raise ValueError("Value, validity and reasons must agree.")
        return self


class Observation(StrictModel):
    frame_index: int
    source_pts: int
    time_base: str
    timestamp_s: float
    inference_timestamp_ms: int
    pose_count: int
    landmarks: list[Landmark]
    raw_landmarks: list[Landmark] = Field(default_factory=list)
    tracking_events: dict[str, int] = Field(default_factory=dict)
    measurement: Measurement
    measurements: dict[str, ProjectedMeasurement] = Field(default_factory=dict)
    in_preparation: bool = True


class VideoInfo(StrictModel):
    path: str
    width: int
    height: int
    duration_s: float
    frame_count: int
    first_pts: int
    time_base: str
    average_fps: float
    rotation: int


class Result(StrictModel):
    schema_version: Literal["1.0", "2.0"] = "2.0"
    app_version: str
    created_at: str
    input_sha256: str
    model: dict
    environment: dict
    config: Config
    video: VideoInfo
    observations: list[Observation]
    notes: list[str]
    valid_fraction: float
    processing_seconds: float
    artifacts: dict
    feedback: dict = Field(default_factory=dict)
