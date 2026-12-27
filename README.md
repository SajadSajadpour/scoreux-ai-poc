# SCORE-UX: tennis stroke video analysis

SCORE-UX is a proof of concept that analyzes a tennis clip with pose tracking. Choose a video and it returns an annotated replay, body-angle measurements and a short written review with a practice suggestion.

Video processing runs locally. Clips are not uploaded to any third-party service.

## Features

- Full-clip analysis from a single video upload
- Whole-body skeleton overlay on the replay
- Knee and elbow flexion, trunk lean, and shoulder and hip tilt
- Smoothing that reduces landmark jitter and rejects sudden tracking jumps
- Estimated movement stages with key frames
- Low-confidence points are marked or withheld, never filled in
- Export to MP4, JSON and CSV

## Tech stack

Python 3.12, MediaPipe Pose Landmarker, OpenCV, PyAV, Pydantic, Streamlit and Plotly.

## Getting started

You need Python 3.12 and [uv](https://docs.astral.sh/uv/). Windows is not supported yet.

```sh
uv sync --locked --python 3.12
uv run --no-sync scoreux download-model
sh launch.sh
```

Open the local address that Streamlit prints, then choose a video. An internet connection is needed for installation and the one-time model download.

Clips can be up to 120 seconds and 500 MB. A fixed side view with one player fully visible works best.

## Command line

```sh
uv run --no-sync scoreux inspect path/to/serve.mp4
uv run --no-sync scoreux analyze path/to/serve.mp4 --start 0.7 --end 2.1 --side left
```

`--start` and `--end` mark the preparation phase in seconds. Results are saved in `results/`.

## Tests

```sh
uv run --no-sync pytest -q
```

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | Streamlit viewer |
| `src/scoreux/` | Video decoding, pose inference, measurement, review and export |
| `tests/` | Automated tests |
| `models/` | Model manifest; the model file is downloaded separately |
| `docs/` | Architecture, validation notes and sources |

## Limitations

- Angles are 2D estimates from the camera view, not true 3D joint angles.
- Movement stages are estimated from body pose. Racket and ball contact are not detected.
- The app does not reliably tell different strokes apart.
- The feedback is general practice guidance. It is not a coaching or medical assessment.

See [Architecture](docs/ARCHITECTURE.md) for the technical details and [Sources](docs/SOURCES.md) for third-party references.
