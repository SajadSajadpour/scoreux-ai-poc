"""Conservative pose-based serve-like sequence estimates, not contact detection.

Detect ordered opposite-arm rise -> overhead reach -> arm lowering. Reject
incomplete cycles and gaps; do not interpolate points or label ball contact.
All thresholds use image-plane torso units / playback seconds and are heuristic.
"""

import math
from statistics import median

from .measurement import point_reasons

PHASE_VERSION = "1.0"


def elevation(o, side, result):
    if o.pose_count != 1 or len(o.landmarks) != 33:
        return None
    p = o.landmarks
    shoulder, wrist = (11, 15) if side == "left" else (12, 16)
    if point_reasons([p[j] for j in (11, 12, 23, 24, shoulder, wrist)], result.config):
        return None
    dx = (p[11].x + p[12].x - p[23].x - p[24].x) * result.video.width / 2
    dy = (p[11].y + p[12].y - p[23].y - p[24].y) * result.video.height / 2
    torso = math.hypot(dx, dy)
    if torso < result.config.min_limb_px:
        return None
    return (p[shoulder].y - p[wrist].y) * result.video.height / torso


def anchor(o):
    return {"frame_index": o.frame_index, "timestamp_s": o.timestamp_s}


def estimate_sequences(result):
    if result.config.clip_role == "synthetic_test":
        return []
    obs = result.observations
    signals = {side: [elevation(o, side, result) for o in obs] for side in ("left", "right")}
    candidates = []
    for side, values in signals.items():
        other = signals["right" if side == "left" else "left"]
        for i in range(2, len(obs) - 2):
            value = values[i]
            if value is None or value < 0.45:
                continue
            elbow = obs[i].measurements.get(side + "_elbow")
            if not elbow or not elbow.valid or elbow.value_deg > 60:
                continue
            local = [
                j
                for j in range(max(0, i - 5), min(len(obs), i + 6))
                if abs(obs[j].timestamp_s - obs[i].timestamp_s) <= 0.16 and values[j] is not None
            ]
            if i != max(local, key=lambda j: values[j]):
                continue
            before = [j for j in range(i) if 0.12 <= obs[i].timestamp_s - obs[j].timestamp_s <= 4]
            raised = [j for j in before if other[j] is not None and other[j] >= 0.5]
            if not raised:
                continue
            toss_peak = max(raised, key=lambda j: other[j])
            if obs[i].timestamp_s - obs[toss_peak].timestamp_s > 2:
                continue
            if other[i] is not None and other[i] >= 0.5:
                continue
            starts = [
                j for j in before if j < toss_peak and other[j] is not None and other[j] <= 0.15
            ]
            if not starts:
                continue
            rise = starts[-1]
            lows = [j for j in range(rise, i) if values[j] is not None and values[j] < -0.25]
            if not lows:
                continue
            bent = [
                j
                for j in range(rise, i)
                if obs[j].timestamp_s < obs[i].timestamp_s - 0.08
                and side + "_elbow" in obs[j].measurements
                and obs[j].measurements[side + "_elbow"].valid
            ]
            if not bent:
                continue
            drop = max(bent, key=lambda j: obs[j].measurements[side + "_elbow"].value_deg)
            # Upward movement begins after the deepest observed arm drop.
            if obs[i].timestamp_s - obs[drop].timestamp_s < 0.08:
                continue
            after = [
                j
                for j in range(i + 1, len(obs))
                if 0.25 <= obs[j].timestamp_s - obs[i].timestamp_s <= 2
                and values[j] is not None
                and values[j] < -0.3
            ]
            if not after:
                continue
            end = after[0]
            # No long confidence holes can bridge the inferred strike-arm cycle.
            valid_times = [
                obs[j].timestamp_s for j in range(rise, end + 1) if values[j] is not None
            ]
            if any(b - a > 0.2 for a, b in zip(valid_times, valid_times[1:])):
                continue
            if obs[end].timestamp_s - obs[rise].timestamp_s < 0.35:
                continue
            start = next(
                (
                    j
                    for j in range(rise, -1, -1)
                    if obs[rise].timestamp_s - obs[j].timestamp_s >= 0.3
                ),
                0,
            )
            candidates.append(
                {
                    "side": side,
                    "start": start,
                    "rise": rise,
                    "upward": drop,
                    "reach": i,
                    "end": end,
                    "strength": value,
                }
            )
    # Suppress duplicate local peaks and opposite-arm interpretations of one cycle.
    chosen = []
    for c in sorted(candidates, key=lambda c: c["strength"], reverse=True):
        if any(
            abs(obs[c["reach"]].timestamp_s - obs[x["reach"]].timestamp_s) < 0.6 for x in chosen
        ):
            continue
        chosen.append(c)
    events = []
    for c in sorted(chosen, key=lambda c: c["reach"]):
        start, rise, up, reach, end = [c[k] for k in ("start", "rise", "upward", "reach", "end")]
        if obs[rise].timestamp_s - obs[start].timestamp_s < 0.12:
            continue
        # Loading marker: robust maximum knee bend before the upward arm motion.
        options = []
        for key in ("left_knee", "right_knee"):
            window = [
                j
                for j in range(rise, up + 1)
                if key in obs[j].measurements and obs[j].measurements[key].valid
            ]
            if len(window) < 3 or len(window) / max(1, up - rise + 1) < 0.7:
                continue
            scores = []
            for a, b, d in zip(window, window[1:], window[2:]):
                if d - a != 2 or obs[d].timestamp_s - obs[a].timestamp_s > 0.2:
                    continue
                scores.append((median(obs[j].measurements[key].value_deg for j in (a, b, d)), b))
            if scores:
                _, idx = max(scores)
                options.append(
                    (
                        len(window) / max(1, up - rise + 1),
                        key,
                        idx,
                        obs[idx].measurements[key].value_deg,
                    )
                )
        leg = None
        if options:
            _, key, idx, _ = max(options, key=lambda x: (x[0], x[3]))
            at_reach = obs[reach].measurements.get(key)
            leg = {
                "metric": key,
                "loading": {**anchor(obs[idx]), "value_deg": obs[idx].measurements[key].value_deg},
                "reach": {**anchor(obs[reach]), "value_deg": at_reach.value_deg}
                if at_reach and at_reach.valid
                else None,
            }
        loading_index = next((x[2] for x in options if leg and x[1] == leg["metric"]), rise)
        stages = []
        for label, a, b, key in [
            ("Preparation", start, rise, rise),
            ("Loading", rise, up, loading_index),
            ("Upward swing", up, reach, reach),
            ("Recovery", reach, end, end),
        ]:
            if b <= a:
                continue
            stages.append(
                {
                    "label": label,
                    "estimated": True,
                    "start_s": obs[a].timestamp_s,
                    "end_s": obs[b].timestamp_s,
                    "key_frame": anchor(obs[key]),
                }
            )
        if len(stages) != 4:
            continue
        events.append(
            {
                "event_id": len(events) + 1,
                "label": "Serve-like sequence",
                "estimated": True,
                "arm_side_estimate": c["side"],
                "stages": stages,
                "reach": anchor(obs[reach]),
                "contact": {
                    "status": "unconfirmed",
                    "reason": "Ball and racket contact are not tracked.",
                },
                "leg": leg,
                "elbow_at_reach": obs[reach].measurements[c["side"] + "_elbow"].value_deg,
                "method_version": PHASE_VERSION,
            }
        )
    return events
