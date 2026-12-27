import csv
import importlib.metadata
import json
import platform
import shutil
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from . import __version__
from .annotation import annotate
from .tracking import PoseStabilizer
from .feedback import build_feedback
from .errors import AnalysisError
from .measurement import measure, measure_all
from .model import DEFAULT_MODEL, metadata, sha256
from .schema import Config, Observation, Result
from .video import VideoWriter, frames, inspect


def analyze(
    video: str | Path,
    config: Config,
    output_root: Path,
    model_path: Path = DEFAULT_MODEL,
    progress=None,
) -> Path:
    """Only production inference is exposed. Test doubles patch PoseEngine in tests."""
    from .inference import PoseEngine

    started = time.perf_counter()
    info = inspect(video)
    if config.end_s > info.duration_s + 0.000001:
        raise AnalysisError("segment_bounds", "Preparation segment ends beyond the video duration.")
    playback_start = (
        config.playback_start_s if config.playback_start_s is not None else config.start_s
    )
    playback_end = config.playback_end_s if config.playback_end_s is not None else config.end_s
    if playback_end > info.duration_s + 0.000001:
        raise AnalysisError("segment_bounds", "Playback ends beyond the video duration.")
    model_info = metadata(model_path)
    input_path = Path(info.path)
    input_hash = sha256(input_path)
    output_root = Path(output_root).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ") + "_" + uuid.uuid4().hex[:6]
    stage = output_root / (".partial_" + run_id)
    final = output_root / run_id
    stage.mkdir()
    engine = None
    writers = []
    try:
        engine = PoseEngine(model_path)
        for name in ("original.mp4", "annotated.mp4"):
            writers.append(VideoWriter(stage / name, info.width, info.height))
        stabilizer = PoseStabilizer(info.width, info.height, config)
        observations = []
        last_ms = -1
        origin = None
        first_key = last_key = peak_key = None
        peak_value = -1
        for f in frames(input_path):
            if f.timestamp < playback_start:
                continue
            if f.timestamp >= playback_end:
                break
            if len(observations) >= (
                14400 if config.segment_selection == "automatic_full_clip" else 3600
            ):
                raise AnalysisError(
                    "segment_frame_limit", "Select at most 3,600 frames for analysis."
                )
            milliseconds = round(f.timestamp * 1000)
            if milliseconds <= last_ms:
                raise AnalysisError(
                    "inference_timing", "Frame spacing is below MediaPipe's millisecond resolution."
                )
            last_ms = milliseconds
            count, raw_landmarks = engine.detect(f.rgb, milliseconds)
            landmarks, tracking_events = stabilizer.update(raw_landmarks, count, f.timestamp)
            m = measure(landmarks, count, info.width, info.height, config)
            obs = Observation(
                frame_index=f.index,
                source_pts=f.pts,
                time_base=str(f.time_base),
                timestamp_s=f.timestamp,
                inference_timestamp_ms=milliseconds,
                pose_count=count,
                landmarks=landmarks,
                raw_landmarks=raw_landmarks,
                tracking_events=tracking_events,
                measurement=m,
                measurements=measure_all(landmarks, count, info.width, info.height, config),
                in_preparation=config.segment_selection == "manual_preparation"
                and config.start_s <= f.timestamp < config.end_s,
            )
            observations.append(obs)
            annotated = annotate(f.rgb, obs, config)
            if origin is None:
                origin = f.timestamp
            duration = min(f.duration, playback_end - f.timestamp)
            writers[0].write(f.rgb, f.timestamp - origin, duration)
            writers[1].write(annotated, f.timestamp - origin, duration)
            key = (obs.frame_index, obs.timestamp_s, annotated)
            if first_key is None:
                first_key = key
            last_key = key
            if (
                (obs.in_preparation or config.segment_selection == "automatic_full_clip")
                and m.valid
                and m.flexion_deg > peak_value
            ):
                peak_value, peak_key = m.flexion_deg, key
            if progress:
                progress(min(1.0, (f.timestamp - playback_start) / (playback_end - playback_start)))
        if not observations:
            raise AnalysisError(
                "empty_segment", "No frame timestamps fall inside the selected segment."
            )
        if config.segment_selection == "manual_preparation" and not any(
            o.in_preparation for o in observations
        ):
            raise AnalysisError(
                "empty_preparation", "No frame lies within the selected preparation interval."
            )
        for writer in writers:
            writer.close()
        writers.clear()
        engine.close()
        engine = None
        if sha256(input_path) != input_hash:
            raise AnalysisError(
                "input_changed", "Input changed during processing; results were discarded."
            )
        # Decode exported videos and verify every frame timestamp before committing.
        expected = [o.timestamp_s - origin for o in observations]
        for name in ("original.mp4", "annotated.mp4"):
            exported = [f.timestamp for f in frames(stage / name)]
            if len(exported) != len(expected) or any(
                abs(a - b) > 0.00001 for a, b in zip(exported, expected)
            ):
                raise AnalysisError(
                    "export_timing", "Encoded video frame timing did not match the source."
                )
        keys = []
        for label, key in (
            ("segment_start", first_key),
            ("segment_end", last_key),
            ("maximum_valid_estimate", peak_key),
        ):
            if key is None:
                continue
            index, timestamp, image = key
            filename = f"{label}_frame_{index:06d}.jpg"
            Image.fromarray(image).save(stage / filename, quality=92)
            keys.append(
                {"label": label, "frame_index": index, "timestamp_s": timestamp, "file": filename}
            )
        withheld = Counter(reason for o in observations for reason in o.measurement.reasons)
        notes = [
            "Whole clip selected automatically; no preparation phase or contact detected."
            if config.segment_selection == "automatic_full_clip"
            else "Manual preparation segment; no automatic phase or contact detection.",
            "Image-plane estimate only. Perspective, occlusion and side swaps can bias it.",
            "Model confidence is not measurement accuracy. Review overlays before interpreting.",
            "Timestamp-aware One Euro smoothing is applied to confident landmarks; temporal jumps are withheld. Raw landmarks and tracking events are retained. No missing samples are filled.",
            "Whole-body playback uses its own selected interval, starts at 0, and omits audio.",
            "Green dots/lines pass tracking gates; amber crosses are uncertain; missing/outside points are omitted.",
            "Joint flexion: 0 degrees straight. Trunk lean: signed from image vertical, positive rightward. Line tilt: signed from horizontal, positive downward rightward, range [-90,90).",
            "These are 2D projections; shoulder/hip tilt is not axial rotation.",
            "Rotation metadata and non-square pixels are rejected; export an upright copy.",
        ]
        notes += [f"Withheld: {reason} ({count} frames)." for reason, count in withheld.items()]
        if config.clip_role == "synthetic_test":
            notes.insert(0, "SYNTHETIC TEST INPUT: not evidence of tennis tracking quality.")
        result = Result(
            app_version=__version__,
            created_at=datetime.now(timezone.utc).isoformat(),
            input_sha256=input_hash,
            model=model_info,
            environment={
                "python": platform.python_version(),
                "platform": platform.platform(),
                **{
                    p: importlib.metadata.version(p)
                    for p in ("mediapipe", "numpy", "av", "opencv-contrib-python", "pydantic")
                },
            },
            config=config,
            video=info,
            observations=observations,
            notes=notes,
            valid_fraction=sum(o.measurement.valid for o in observations) / len(observations),
            processing_seconds=time.perf_counter() - started,
            artifacts={
                "original": "original.mp4",
                "annotated": "annotated.mp4",
                "playback_origin_s": origin,
                "key_frames": keys,
                "measurements": "measurements.csv",
                "whole_body": "whole_body.csv",
            },
        )
        result.feedback = build_feedback(result)
        (stage / "result.json").write_text(result.model_dump_json(indent=2))
        with (stage / "measurements.csv").open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(
                [
                    "frame_index",
                    "source_pts",
                    "time_base",
                    "timestamp_s",
                    "side",
                    "valid",
                    "estimated_image_plane_flexion_deg",
                    "reasons",
                ]
            )
            for o in observations:
                writer.writerow(
                    [
                        o.frame_index,
                        o.source_pts,
                        o.time_base,
                        o.timestamp_s,
                        config.side,
                        o.measurement.valid,
                        o.measurement.flexion_deg,
                        "|".join(o.measurement.reasons),
                    ]
                )
        with (stage / "whole_body.csv").open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(
                [
                    "frame_index",
                    "timestamp_s",
                    "in_preparation",
                    "metric",
                    "valid",
                    "value_deg",
                    "reasons",
                ]
            )
            for o in observations:
                for name, value in o.measurements.items():
                    writer.writerow(
                        [
                            o.frame_index,
                            o.timestamp_s,
                            o.in_preparation,
                            name,
                            value.valid,
                            value.value_deg,
                            "|".join(value.reasons),
                        ]
                    )
        artifacts = {p.name: sha256(p) for p in stage.iterdir() if p.is_file()}
        (stage / "complete.json").write_text(json.dumps(artifacts, indent=2))
        stage.rename(final)
        if progress:
            progress(1.0)
        return final
    except Exception as exc:
        if isinstance(exc, AnalysisError):
            raise
        raise AnalysisError("analysis_failed", str(exc)) from exc
    finally:
        if engine is not None:
            engine.close()
        for writer in writers:
            try:
                writer.close()
            except Exception:
                pass
        if stage.exists():
            shutil.rmtree(stage)


def load_result(folder: Path) -> Result:
    folder = folder.resolve()
    try:
        manifest = json.loads((folder / "complete.json").read_text())
        if "result.json" not in manifest:
            raise ValueError("Missing result manifest entry")
        for name, digest in manifest.items():
            if Path(name).name != name or sha256(folder / name) != digest:
                raise ValueError("Saved artifact is missing or changed")
        result = Result.model_validate_json((folder / "result.json").read_text())
        names = [
            result.artifacts["original"],
            result.artifacts["annotated"],
            result.artifacts["measurements"],
        ]
        if "whole_body" in result.artifacts:
            names.append(result.artifacts["whole_body"])
        names += [k["file"] for k in result.artifacts["key_frames"]]
        if any(n not in manifest or Path(n).name != n for n in names):
            raise ValueError("Unverified artifact reference")
        return result
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise AnalysisError("saved_result_invalid", f"Cannot open completed result: {exc}") from exc
