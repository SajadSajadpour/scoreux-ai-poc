"""Development tracking checkpoint; never opens the reserved source 2.mp4."""

import json
from pathlib import Path

from scoreux.automatic import analyze_entire_clip
from scoreux.pipeline import load_result
from scoreux.measurement import METRICS

ROOT = Path(__file__).resolve().parents[1]
SELECTED = ["dev_flat_side_slow", "dev_slice_side_slow", "dev_nadal_slow"]
report = []
for name in SELECTED:
    source = ROOT / "data/prepared" / name / "clip.mp4"
    folder = analyze_entire_clip(source, ROOT / "results")
    result = load_result(folder)
    entry = {
        "clip": name,
        "role": "development",
        "playback": "slow_motion_as_downloaded",
        "normal_speed_validated": False,
        "phase_or_contact_ground_truth": False,
        "result": str(folder),
        "frame_count": len(result.observations),
        "processing_seconds": result.processing_seconds,
        "metric_coverage": {
            key: sum(o.measurements[key].valid for o in result.observations)
            / len(result.observations)
            for key in METRICS
        },
        "no_pose_frames": sum(o.pose_count == 0 for o in result.observations),
        "multiple_pose_frames": sum(o.pose_count > 1 for o in result.observations),
    }
    report.append(entry)
    (ROOT / "data/prepared/tracking_checkpoint.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(entry), flush=True)
