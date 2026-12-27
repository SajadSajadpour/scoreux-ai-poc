"""Causal One Euro filtering in square-pixel / image-diagonal coordinates.

Reject excessive raw displacement before smoothing. Never hold/interpolate a
missing sample. Reacquire a sustained new location after two consistent samples.
Defaults are engineering heuristics, not validated biomechanical speed limits.
"""

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .errors import AnalysisError


def alpha(cutoff, dt):
    return 1 / (1 + 1 / (2 * math.pi * cutoff * dt))


@dataclass
class State:
    time: float
    raw: np.ndarray
    filtered: np.ndarray
    derivative: np.ndarray


class PoseStabilizer:
    def __init__(self, width, height, config):
        self.scale = np.array([width, height]) / math.hypot(width, height)
        self.config = config
        self.states = {}
        self.pending = {}
        self.last_time = None

    def update(self, landmarks, pose_count, timestamp):
        if self.last_time is not None and timestamp <= self.last_time:
            raise AnalysisError("tracking_timestamp", "Tracking timestamps must increase.")
        self.last_time = timestamp
        events = Counter()
        if pose_count != 1 or len(landmarks) != 33:
            events["pose_reset"] = int(bool(self.states))
            self.states.clear()
            self.pending.clear()
            return [], dict(events)
        output = []
        cfg = self.config
        for i, point in enumerate(landmarks):
            reasons = []
            if point.visibility < cfg.visibility:
                reasons.append("low_visibility")
            if point.presence < cfg.presence:
                reasons.append("low_presence")
            if not (0 <= point.x <= 1 and 0 <= point.y <= 1):
                reasons.append("outside_frame")
            if reasons:
                self.states.pop(i, None)
                self.pending.pop(i, None)
                output.append(point.model_copy(update={"tracking_reasons": reasons}))
                events["confidence_withheld"] += 1
                continue
            raw = np.array([point.x, point.y]) * self.scale
            state = self.states.get(i)
            if state and timestamp - state.time > cfg.tracking_reset_gap_s:
                state = None
                self.pending.pop(i, None)
                events["gap_reset"] += 1
            if state:
                dt = timestamp - state.time
                speed = np.linalg.norm(raw - state.raw) / dt
                if speed > cfg.max_landmark_speed:
                    previous = self.pending.get(i)
                    if (
                        previous is not None
                        and timestamp - previous[0] <= cfg.tracking_reset_gap_s
                        and np.linalg.norm(raw - previous[1]) <= cfg.reacquire_distance
                    ):
                        state = None
                        events["reacquired"] += 1
                    else:
                        self.pending[i] = (timestamp, raw)
                        output.append(
                            point.model_copy(
                                update={
                                    "visibility": 0.0,
                                    "presence": 0.0,
                                    "tracking_reasons": ["temporal_jump"],
                                }
                            )
                        )
                        events["jump_withheld"] += 1
                        continue
                self.pending.pop(i, None)
            if state is None:
                self.states[i] = State(timestamp, raw, raw.copy(), np.zeros(2))
                filtered = raw
            else:
                derivative_alpha = alpha(cfg.smoothing_derivative_cutoff_hz, dt)
                derivative = (
                    derivative_alpha * (raw - state.raw) / dt
                    + (1 - derivative_alpha) * state.derivative
                )
                cutoff = cfg.smoothing_min_cutoff_hz + cfg.smoothing_beta * np.linalg.norm(
                    derivative
                )
                weight = alpha(cutoff, dt)
                filtered = weight * raw + (1 - weight) * state.filtered
                self.states[i] = State(timestamp, raw, filtered, derivative)
                events["smoothed"] += 1
            xy = filtered / self.scale
            output.append(
                point.model_copy(
                    update={"x": float(xy[0]), "y": float(xy[1]), "tracking_reasons": []}
                )
            )
        return output, dict(events)
