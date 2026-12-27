# Version 0.4 tracking stabilization

PoseStabilizer applies a causal One Euro filter independently per confident
landmark, using actual source timestamps. Coordinates are scaled to square-pixel
image-diagonal units before filtering, preserving image aspect ratio. Defaults:
minimum cutoff 1.5 Hz, derivative cutoff 1 Hz, beta 40, maximum raw speed 6 image
diagonals/second, reset gap 0.2 seconds, reacquisition distance 0.06 diagonals.
All parameters are recorded in result.config. These are feasibility defaults,
not validated human motion limits. The global motion response was adjusted using
the existing development clip; no clip-specific overrides are used. A new held-out
clip is needed to assess generalization.

Raw displacement is checked before filtering. A rejected jump receives the
explicit temporal_jump reason and zero visibility/presence, withholding connected
measurements and lines. Two consistent samples at a sustained new location permit
reacquisition; confidence loss, pose loss, multiple people, and long time gaps reset
filter history. Missing samples remain missing; no hold-last-position or gap
interpolation is used. A new valid sample initializes directly after confidence
loss. This may still cause a visible transition when tracking returns.

Observation.raw_landmarks retains original model outputs; Observation.landmarks
contains filtered/gated points, used consistently by overlays and geometry.
tracking_events records smoothing/rejections/resets per frame. These fields are
optional for older files. Existing JSON/CSV validity and artifact checks remain.
App version 0.4 bypasses older cached overlays. The filter adds some lag and cannot
correct a plausible wrong pose, establish identity, or guarantee anatomical sides.

Algorithm reference (checked 2026-11-06): https://gery.casiez.net/1euro/
Casiez, Roussel and Vogel, CHI 2012. An independent implementation of the published
filter equations is used. No new dependency or remote inference was introduced.

# Version 0.2 extension

Whole-body connections use the 33-landmark pose topology. Only endpoints passing
visibility/presence and image-bound gates are connected; uncertain in-frame points
use amber crosses. Pillow renders the body, face, hands and feet.

Seven named ProjectedMeasurement values are stored per observation: bilateral
knee and elbow flexion, trunk lean and shoulder/hip line tilt. Each has independent
validity and reasons. Pixel-aspect correction is applied before all geometry.
Joint flexion is 180° minus included joint angle. Trunk lean uses the shoulder
midpoint minus hip midpoint and atan2(dx,-dy), signed from vertical. Line tilt
uses atan2(dy,dx), wrapped to [-90,90); positive slopes descend toward screen right.
These are projected angles, with no axial-rotation interpretation.

Config optionally includes playback bounds enclosing preparation. Playback is
limited to 30 seconds / 3,600 frames; preparation remains limited to 15 seconds.
Without playback bounds, CLI behavior retains the preparation-only interval.
Each observation records in_preparation. The maximum selected-knee key frame
is restricted to preparation. JSON schema 2.0 and whole_body.csv hold the new
measurements. Schema 1.0 files still load through default empty measurements.
The legacy measurement and measurements.csv are retained for existing consumers.

# Architecture and decisions

`video.py` validates/decodes local video and writes timestamp-aware MP4;
`inference.py` communicates with a local `worker.py` process running MediaPipe Tasks;
`measurement.py` gates and measures;
`annotation.py` renders evidence; `schema.py` defines validated results;
`pipeline.py` orchestrates and commits exports; `model.py` verifies/downloads
the model; `cli.py` and `app.py` are independent adapters.

Actual macOS testing exposed duplicate Objective-C FFmpeg classes when PyAV and
MediaPipe's OpenCV dependency loaded in the same process. Inference therefore runs
in one local subprocess per run, using stdin/stdout pipes (no server or network).
One RGB frame is sent at a time; results are validated on return. The worker has
a 120-second response timeout and is closed on success/error. Pillow renders
overlays/JPEGs in the parent, so PyAV and OpenCV no longer share a process.
This adds startup and frame-copy cost, included in measured processing time.
The pipe readiness implementation targets this macOS/POSIX POC; Windows is not
validated and would require adapting pipe timeout handling.

## Coordinates and validity

Use MediaPipe normalized image landmarks, x rightward and y downward, origin at
the top-left. The selected anatomical hip/knee/ankle IDs are 23/25/27 (left) or
24/26/28 (right). Convert `(x,y)` to `(x*width,y*height)` before measuring; measuring
directly in normalized coordinates distorts angles in non-square images.
Square-pixel inputs only. No z/world-coordinate or metric claims are made.

Flexion estimate = `180° - acos(dot(hip-knee, ankle-knee) / (norms))`.
Straight in the image plane is 0°. This is a projected estimate, not true 3D joint
flexion. Side view reduces but does not remove projection bias. Anatomical side
must be selected manually and verified in overlays; mirrored clips can confuse it.

Withhold if zero/multiple poses, missing landmarks, visibility or presence below
0.7 at any of the three joints, points outside the frame, or either projected
limb shorter than 10 pixels. NaN/infinite data fails schema validation and the
run fails rather than emitting a fabricated number. Missing values are JSON null
and empty CSV fields with explicit reasons. No app interpolation or smoothing.
MediaPipe VIDEO mode has its own tracking behavior. Confidence gates are heuristic
feasibility defaults, not calibrated uncertainty or biomechanics validation.
There is no temporal outlier or identity-lock guarantee. A plausible but wrong
high-confidence pose can pass; visual inspection remains required.

The model is asked for up to two poses so detected bystanders cause withholding;
this cannot guarantee detection of every person. Use single-player footage.

## Timing and bounds

PyAV supplies actual presentation timestamps and time bases. Time zero is the
first decoded video PTS. Decode sequentially in display order; no frame-count/FPS
timestamp substitution or seeking assumptions. Inspect the whole bounded clip
first, then infer every frame whose start lies in `[start,end)`. No warm-up frames
precede the segment, so early tracking may be less stable. The final displayed
frame duration is clipped to the selected endpoint. A segment can start between
frames: playback begins at the first included frame, explicitly recorded.

VIDEO API timestamps are rounded to milliseconds; original PTS remains in the
result. A rounding collision fails instead of advancing a fake timestamp. MP4
encoding uses microsecond PTS and explicit durations, H.264/yuv420p, no B frames,
and no audio. Completed exports are decoded and every frame timestamp checked
against the source within 10 microseconds before publishing the run. Tests also
verify final duration and variable-rate timing. PyAV bundles FFmpeg libraries;
a separate FFmpeg command-line installation is unnecessary.

Caps: 500 MB, 120 seconds, 14,400 source frames, 4K-equivalent pixel count;
analysis segment ≤15 seconds and ≤1,800 frames. Decode with one-frame lookahead;
retain only observations and start/end/maximum-estimate images, not the video in
RAM. Upload widgets can hold up to the 500 MB upload limit in memory; entering a
path avoids that copy. Inspection needs a full bounded decode. No real-time
performance promise. Rotated metadata, non-square pixels, multiple video streams,
missing/nonmonotonic PTS, or missing final frame duration cause actionable errors.
Export an upright square-pixel MP4 locally when needed. No remote media protocols
are allowed by the decoder.

## Reliability and isolation

Writes go to a hidden staging directory. Only after JSON/CSV/MP4/JPEG exports and
checksums succeed is it renamed to a completed unique folder. Normal exceptions
clean staging; abrupt termination may leave `.partial_*`, ignored by the viewer.
Input is hashed before and after inference to detect changes. Saved-run loading
validates schema and every artifact checksum, including path confinement to the
run folder. This detects accidental edits, not malicious rewriting of manifests.
Do not modify a source file during inspection/analysis. Processing time covers
inspection, hashing, inference, encoding and export validation, ending before
final JSON/CSV/manifest writes. It is not model-only latency.

No uploads to third parties. Streamlit uploads are browser-to-loopback only.
All fonts/charts are bundled/local; no external CSS, tracking, or remote scripts
are requested by application code. Project remains independent of personal IP.

## Scope intentionally deferred

Automatic phases, ball/racket/contact detection, technique grading, automatic
corrections, medical use, calibrated 3D angles, cross-player comparison, remote
hosting, authentication, databases, and live-camera analysis are out of scope.
Tracking feasibility on supplied videos is the first external acceptance gate.
