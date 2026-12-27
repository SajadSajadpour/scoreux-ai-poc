# Downloaded footage checkpoint — 2026-11-06

Three local downloads were found in data/. Originals were retained unchanged:

| Source | Resolution | Downloaded FPS | Length | Allocation |
|---|---|---|---|---|
| 1.mp4 | 1920×1080 | 25 | 691.84 s | Development, professional slow-motion compilation |
| 2.mp4 | 1920×1080 | 30 | 1119.37 s | Reserved source; metadata/hash only, no pixel inspection or inference |
| 3.mp4 | 1920×1080 | 24 | 262.50 s | Development, flat/slice/kick demonstration |

The original files exceed the app's 120-second limit. Six manually reviewed
excerpts (6–23 seconds) are prepared under data/prepared/. All are labeled slow
motion as downloaded. Downloaded FPS is not assumed to be original capture FPS;
slowdown factors are unknown. No speed reconstruction, cropping or resizing was
performed. H.264 re-encoding omits audio. Each clip has a provenance manifest,
source/output timestamps and SHA-256. All six exports were re-decoded and verified
for frame count, per-frame timestamps, final duration and checksum.

## Actual production-pipeline tracking checks

The same automatic pipeline/settings were used, without per-clip code or tuning.

| Development excerpt | Frames | Processing | Left/right knee coverage | Left/right elbow coverage |
|---|---|---|---|---|
| dev_flat_side_slow | 144 | 11.81 s | 99.3% / 99.3% | 89.6% / 99.3% |
| dev_slice_side_slow | 144 | 11.55 s | 98.6% / 99.3% | 89.6% / 98.6% |
| dev_nadal_slow | 325 | 29.77 s | 47.4% / 24.3% | 95.1% / 53.2% |

Flat/slice clips each had one multiple-pose frame, correctly withheld. Neither
had missing-pose frames. Nadal had no missing/multiple-pose frames, but poor knee
coverage and inconsistent right elbow coverage; do not use it as a reliable
whole-body measurement demonstration. Keep it as a challenging example. Occlusion,
framing and side assignment need further manual frame review; coverage alone
cannot distinguish a correct pose from a confident wrong pose.

Maximum-selected-knee frames from the flat/slice outputs were visually inspected.
Some uncertain hand/arm points are explicitly omitted/marked. This is not a
complete frame-by-frame accuracy review or proof that smoothing is correct.

The front-flat, rear-kick and Djokovic excerpts are prepared but were not yet run
through inference at this checkpoint. Outputs and exact runtime/coverage are
recorded in data/prepared/tracking_checkpoint.json. The two side-view results are
ready as development inputs for phase annotation and comparisons.

## Remaining data work

- Define/annotate event boundaries and preparation, loading, upward swing,
  contact intervals and follow-through; no phase/contact ground truth was created.
- Some excerpts include the beginning of adjacent repetitions; annotate actual
  event boundaries rather than assuming exactly one action per clip.
- Source-3 excerpts show one performer; different views are not independent people.
- Source-2 reservation is source-level only. Person-disjointness, normal/slow
  playback and suitability are unconfirmed. Inspect it only after freezing the
  development settings; do not tune against resulting held-out inference.
- Current slow-motion excerpts cannot establish normal-speed timing/performance,
  ball speed, real-world phase duration or generalization to normal phone footage.
- Spin types come from source section labels; they were not independently verified.
- No fault/correction ground truth, ball/racket evaluation or stroke-classification
  validation is implied. No videos or analysis outputs were externally shared.
