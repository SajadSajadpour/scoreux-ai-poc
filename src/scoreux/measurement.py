import math

import numpy as np

from .schema import Config, Landmark, Measurement


def knee_indices(side: str):
    return (23, 25, 27) if side == "left" else (24, 26, 28)


def measure(
    landmarks: list[Landmark], pose_count: int, width: int, height: int, config: Config
) -> Measurement:
    if pose_count != 1:
        return Measurement(
            valid=False, reasons=["no_pose" if pose_count == 0 else "multiple_people"]
        )
    if len(landmarks) != 33:
        return Measurement(valid=False, reasons=["incomplete_landmarks"])
    points = [landmarks[i] for i in knee_indices(config.side)]
    reasons = sorted({reason for p in points for reason in p.tracking_reasons})
    if any(p.visibility < config.visibility for p in points):
        reasons.append("low_visibility")
    if any(p.presence < config.presence for p in points):
        reasons.append("low_presence")
    if any(not (0 <= p.x <= 1 and 0 <= p.y <= 1) for p in points):
        reasons.append("outside_frame")
    # Normalized x and y have different scales: use square-pixel display coordinates.
    hip, knee, ankle = [np.array([p.x * width, p.y * height]) for p in points]
    a, b = hip - knee, ankle - knee
    lengths = np.linalg.norm(a), np.linalg.norm(b)
    if min(lengths) < config.min_limb_px:
        reasons.append("degenerate_or_short_limb")
    if reasons:
        return Measurement(valid=False, reasons=reasons)
    cosine = float(np.clip(np.dot(a, b) / (lengths[0] * lengths[1]), -1, 1))
    return Measurement(valid=True, flexion_deg=180 - math.degrees(math.acos(cosine)))


METRICS = {
    "left_knee": "Left knee flexion",
    "right_knee": "Right knee flexion",
    "left_elbow": "Left elbow flexion",
    "right_elbow": "Right elbow flexion",
    "trunk_lean": "Trunk lean from vertical",
    "shoulder_tilt": "Shoulder line tilt",
    "hip_tilt": "Hip line tilt",
}
JOINTS = {
    "left_knee": (23, 25, 27),
    "right_knee": (24, 26, 28),
    "left_elbow": (11, 13, 15),
    "right_elbow": (12, 14, 16),
}


def point_reasons(points, config):
    reasons = sorted({reason for p in points for reason in p.tracking_reasons})
    if any(p.visibility < config.visibility for p in points):
        reasons.append("low_visibility")
    if any(p.presence < config.presence for p in points):
        reasons.append("low_presence")
    if any(not (0 <= p.x <= 1 and 0 <= p.y <= 1) for p in points):
        reasons.append("outside_frame")
    return reasons


def measure_all(landmarks, pose_count, width, height, config):
    from .schema import ProjectedMeasurement

    output = {}
    for name in METRICS:
        ids = JOINTS.get(
            name,
            {"trunk_lean": (11, 12, 23, 24), "shoulder_tilt": (11, 12), "hip_tilt": (23, 24)}.get(
                name
            ),
        )
        reason = (
            ["no_pose" if pose_count == 0 else "multiple_people"]
            if pose_count != 1
            else ["incomplete_landmarks"]
            if len(landmarks) != 33
            else []
        )
        if not reason:
            points = [landmarks[i] for i in ids]
            reason = point_reasons(points, config)
            xy = [np.array([p.x * width, p.y * height]) for p in points]
            if name in JOINTS:
                a, b = xy[0] - xy[1], xy[2] - xy[1]
                lengths = np.linalg.norm(a), np.linalg.norm(b)
                if min(lengths) < config.min_limb_px:
                    reason.append("degenerate_or_short_limb")
                if not reason:
                    value = 180 - math.degrees(
                        math.acos(float(np.clip(np.dot(a, b) / (lengths[0] * lengths[1]), -1, 1)))
                    )
            else:
                vector = (
                    (xy[0] + xy[1]) / 2 - (xy[2] + xy[3]) / 2
                    if name == "trunk_lean"
                    else xy[1] - xy[0]
                )
                if np.linalg.norm(vector) < config.min_limb_px:
                    reason.append("degenerate_or_short_limb")
                if not reason:
                    value = (
                        math.degrees(math.atan2(vector[0], -vector[1]))
                        if name == "trunk_lean"
                        else (math.degrees(math.atan2(vector[1], vector[0])) + 90) % 180 - 90
                    )
        output[name] = ProjectedMeasurement(
            valid=not reason, value_deg=None if reason else value, reasons=reason
        )
    return output
