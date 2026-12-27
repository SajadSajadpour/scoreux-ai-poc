"""New-style evaluation: source-editor BEFORE/AFTER labels, no phase retuning."""

import json
from pathlib import Path

from prepare_downloads import prepare
import prepare_downloads
from scoreux.automatic import analyze_entire_clip
from scoreux.pipeline import load_result
from scoreux.review import build_review, review_text
from scoreux.measurement import METRICS

ROOT = Path(__file__).resolve().parents[1]
# Use the existing timestamp-preserving exporter with independent output catalog.
prepare_downloads.CUTS = [
    (
        "anna-serve-lesson.mp4",
        706,
        713,
        "anna_before_slow",
        "rear-side",
        "serve; BEFORE label in source",
    ),
    (
        "anna-serve-lesson.mp4",
        714,
        721,
        "anna_after_slow",
        "rear-side",
        "serve; AFTER label in source",
    ),
]
# Preserve the existing development catalog: exporter writes a full summary for its cuts.
catalog = ROOT / "data/prepared/development_clips.json"
previous = json.loads(catalog.read_text()) if catalog.exists() else []
prepare()
added = json.loads(catalog.read_text())
combined = {item["name"]: item for item in previous + added}
catalog.write_text(json.dumps(list(combined.values()), indent=2))
report = []
for name in ["anna_before_slow", "anna_after_slow"]:
    path = ROOT / "data/prepared" / name / "clip.mp4"
    folder = analyze_entire_clip(path, ROOT / "results")
    result = load_result(folder)
    review = build_review(result, result.feedback)
    out = path.parent
    (out / "stage_review_v2.json").write_text(json.dumps(review, indent=2))
    (out / "stage_review_v2.txt").write_text(review_text(review))
    entry = {
        "clip": name,
        "source_editor_label": "BEFORE" if "before" in name else "AFTER",
        "correctness_verified": False,
        "slowdown_factor": "unknown; source playback preserved",
        "result": str(folder),
        "processing_seconds": result.processing_seconds,
        "frames": len(result.observations),
        "estimated_sequences": len(review["sequences"]),
        "coverage": {
            key: sum(o.measurements[key].valid for o in result.observations)
            / len(result.observations)
            for key in METRICS
        },
        "multiple_pose_frames": sum(o.pose_count > 1 for o in result.observations),
    }
    report.append(entry)
    (ROOT / "data/prepared/anna/checkpoint.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(entry), flush=True)
