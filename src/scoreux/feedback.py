"""Local, deterministic observations and bounded coaching-resource routing.

The overhead cue is a pose heuristic, NOT a trained tennis-stroke classifier.
No angle threshold is used to diagnose a technique error.
"""

from .measurement import METRICS, point_reasons

SERVE_VIDEO = "https://www.tennis.com/news/articles/video-serve-fundamentals-part-1"
SERVE_GUIDE = "https://www.usta.com/en/home/improve/tips-and-instruction/national/learning-the-basics--serve.html"
GENERAL_GUIDE = "https://www.lta.org.uk/play/tennis-tips-and-techniques/"


def build_feedback(result):
    observations = result.observations
    summaries = []
    for key, label in METRICS.items():
        valid = [o for o in observations if key in o.measurements and o.measurements[key].valid]
        coverage = len(valid) / len(observations)
        entry = {
            "metric": key,
            "label": label,
            "valid_frames": len(valid),
            "total_frames": len(observations),
            "coverage": coverage,
        }
        # A readable range only when at least 70% of frames support this metric.
        # This threshold describes coverage, not biomechanical certainty.
        if coverage >= 0.7:
            low = min(valid, key=lambda o: o.measurements[key].value_deg)
            high = max(valid, key=lambda o: o.measurements[key].value_deg)
            entry.update(
                min_deg=low.measurements[key].value_deg,
                max_deg=high.measurements[key].value_deg,
                min_frame=low.frame_index,
                max_frame=high.frame_index,
                min_time_s=low.timestamp_s,
                max_time_s=high.timestamp_s,
            )
        summaries.append(entry)
    # Require a sustained overhead wrist/shoulder relationship, not a single noisy frame.
    overhead = []
    streak_start = previous_time = None
    for o in observations:
        p = o.landmarks
        cue = (
            o.pose_count == 1
            and len(p) == 33
            and any(
                not point_reasons([p[w], p[s]], result.config) and p[w].y < p[s].y - 0.05
                for w, s in ((15, 11), (16, 12))
            )
        )
        if cue:
            if (
                streak_start is None
                or previous_time is None
                or o.timestamp_s - previous_time > 0.15
            ):
                streak_start = o.timestamp_s
            if o.timestamp_s - streak_start >= 0.16:
                overhead.append({"frame_index": o.frame_index, "timestamp_s": o.timestamp_s})
        else:
            streak_start = None
        previous_time = o.timestamp_s
    synthetic = result.config.clip_role == "synthetic_test"
    candidate = bool(overhead) and not synthetic
    weak = [m["label"] for m in summaries if m["coverage"] < 0.7]
    strong = [m["label"] for m in summaries if m["coverage"] >= 0.7]
    resources = (
        [
            {
                "title": "Watch: Serve fundamentals — Yann Auzoux / Tennis.com",
                "url": SERVE_VIDEO,
                "kind": "video lesson",
            },
            {"title": "Read: Serve basics — USTA", "url": SERVE_GUIDE, "kind": "guide"},
        ]
        if candidate
        else [
            {
                "title": "Tennis tips and techniques — LTA",
                "url": GENERAL_GUIDE,
                "kind": "general learning",
            }
        ]
    )
    tips = (
        [
            {
                "title": "Practice idea: toss consistency",
                "text": "If this is a serve, practise a repeatable toss before combining it with the swing. This is a general serve drill, not a detected fault.",
                "source": SERVE_GUIDE,
            },
            {
                "title": "Practice idea: a comfortable throwing motion",
                "text": "If this is a serve, use the linked lesson to rehearse a comfortable throwing action. This clip does not establish a specific technique correction.",
                "source": SERVE_VIDEO,
            },
        ]
        if candidate
        else []
    )
    return {
        "version": "1.0",
        "scope": "entire_clip",
        "stroke": {
            "label": "Overhead motion — possible serve or smash"
            if candidate
            else "Stroke not identified",
            "method": "Unvalidated wrist-above-shoulder pose heuristic; no racket or ball detection.",
            "evidence": overhead[:1] if candidate else [],
            "limitations": "Cannot distinguish serve from smash, forehand from backhand, or separate multiple strokes.",
        },
        "summary": (
            "Synthetic test input; no coaching conclusions."
            if synthetic
            else f"Analyzed {len(observations)} frames across the full {result.video.duration_s:.2f}-second clip. "
            + (f"{len(strong)} of 7 measurements have at least 70% tracking coverage.")
        ),
        "measurements": summaries,
        "tracking_action": (
            "Keep the full body visible with stable lighting and a fixed camera. "
            "Try a second angle for: " + ", ".join(weak) + "."
            if weak
            else "Tracking coverage is sufficient to review the projected measurements. Coverage does not establish accuracy."
        ),
        "correction_status": "No technique fault or personalized correction can be established reliably by this pose-only POC.",
        "practice_suggestions": tips,
        "resources": [] if synthetic else resources,
        "resource_note": "Links are optional and require internet; analysis and feedback stay local. Resources checked 2026-11-06. Serve resources are provisional when an overhead motion is found.",
    }
