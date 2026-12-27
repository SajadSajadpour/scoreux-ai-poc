"""Prepare reviewed development excerpts without changing source playback speed.

This is manual dataset preparation, not automatic stroke/phase detection.
The reserved source 2.mp4 must not be opened here.
"""

import json
from pathlib import Path

import av

from scoreux.model import sha256
from scoreux.video import VideoWriter, inspect, frames

ROOT = Path(__file__).resolve().parents[1]
CUTS = [
    ("3.mp4", 54, 60, "dev_flat_front_slow", "front", "flat (source section label)"),
    ("3.mp4", 64, 70, "dev_flat_side_slow", "side", "flat (source section label)"),
    ("3.mp4", 120, 126, "dev_slice_side_slow", "side", "slice (source section label)"),
    ("3.mp4", 176, 184, "dev_kick_rear_slow", "rear", "kick (source section label)"),
    ("1.mp4", 16, 29, "dev_nadal_slow", "front-side", "serve"),
    ("1.mp4", 104, 127, "dev_djokovic_slow", "side", "serve"),
]


def prepare():
    root = ROOT / "data/prepared"
    root.mkdir(exist_ok=True)
    hashes = {source: sha256(ROOT / "data" / source) for source, *_ in CUTS}
    entries = []
    for source, start, end, name, view, stroke in CUTS:
        final = root / name
        if final.exists():
            entries.append(json.loads((final / "provenance.json").read_text()))
            continue
        stage = root / (".partial_" + name)
        stage.mkdir()
        source_path = ROOT / "data" / source
        mapping = []
        writer = None
        try:
            with av.open(str(source_path), options={"protocol_whitelist": "file"}) as c:
                stream = c.streams.video[0]
                origin = float((stream.start_time or 0) * stream.time_base)
                c.seek(
                    int((origin + start) / float(stream.time_base)), stream=stream, backward=True
                )
                output_origin = None
                for f in c.decode(stream):
                    if f.pts is None:
                        raise ValueError("Missing source PTS")
                    t = float(f.pts * f.time_base) - origin
                    if t < start:
                        continue
                    if t >= end:
                        break
                    if not f.duration:
                        raise ValueError("Missing source frame duration")
                    if output_origin is None:
                        output_origin = t
                        writer = VideoWriter(stage / "clip.mp4", f.width, f.height)
                    writer.write(
                        f.to_ndarray(format="rgb24"),
                        t - output_origin,
                        min(float(f.duration * f.time_base), end - t),
                    )
                    mapping.append(
                        {
                            "source_pts": f.pts,
                            "source_time_base": str(f.time_base),
                            "source_timestamp_s": t,
                            "output_timestamp_s": t - output_origin,
                        }
                    )
            if writer is None:
                raise ValueError("No frames in cut")
            writer.close()
            writer = None
            info = inspect(stage / "clip.mp4")
            times = [f.timestamp for f in frames(stage / "clip.mp4")]
            assert len(times) == len(mapping)
            assert all(abs(t - m["output_timestamp_s"]) < 1e-5 for t, m in zip(times, mapping))
            assert abs(info.duration_s - (end - output_origin)) < 1e-5
            entry = {
                "name": name,
                "role": "development",
                "source": source,
                "source_sha256": hashes[source],
                "requested_source_interval_s": [start, end],
                "playback": "slow_motion_as_downloaded",
                "speed_factor": "unknown; not restored or assumed",
                "view": view,
                "stroke_label": stroke,
                "label_provenance": "manual review of source section; spin not independently verified",
                "processing": "silent H.264 re-encode, no crop/resize/speed change",
                "clip_sha256": sha256(stage / "clip.mp4"),
                "frames": mapping,
                "duration_s": info.duration_s,
                "frame_count": info.frame_count,
                "path": str(final / "clip.mp4"),
            }
            (stage / "provenance.json").write_text(json.dumps(entry, indent=2))
            stage.rename(final)
            entries.append(entry)
            print(name, info.frame_count, info.duration_s, flush=True)
        finally:
            if writer:
                writer.close()
    summary = [{k: v for k, v in e.items() if k != "frames"} for e in entries]
    (root / "development_clips.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    prepare()
