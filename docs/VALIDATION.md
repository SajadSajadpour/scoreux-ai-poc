# Stabilization check — version 0.4.1, 2026-11-06

46 tests passed in 3.43 seconds. Lint passed. Tests cover stationary jitter,
fast movement response, timestamp-dependent filtering, isolated jump withholding,
sustained-location reacquisition, confidence loss, pose loss and long-gap resets.
Existing geometry, exports, raw native inference and automatic UI tests also pass.

The same local development serve was reanalyzed using actual pretrained inference:
367 frames / 14.68 seconds; processing 46.64 seconds. Saved result:
results/20261106T181106_347607Z_9b3cf7/.
Raw landmarks, filtered landmarks, configuration and per-frame events are retained.
The selected frame at 13.08 seconds was visually inspected for body alignment.

During source seconds 0–10, using confident consecutive samples, second-difference
RMS displacement dropped from 26.95 to 14.00 pixels for torso landmarks and from
63.66 to 46.38 pixels for wrists (about 48% and 27% reductions). This roughness
metric also includes real acceleration; reduction is not proof of greater accuracy.
During 12.5–13.8 seconds, wrist filtered/raw offsets were median 11.06 pixels,
maximum 42.62 pixels at 1920×1080. Raw estimates are not ground truth. A slower
initial filter produced median 54.94 / max 159.34 pixels and was revised before
completion. The final global beta is 40; the development clip informed that choice.

All 367 frame timestamps were verified during export; no frames or missing points
were synthesized. Smoothing can still lag fast motion and cannot correct a
plausible wrong pose or guarantee anatomical identity. New held-out footage and
human playback review remain necessary. Restart the viewer to load new modules;
versioned caching keeps older overlays from being reused for version 0.4.1.

Historical verification records follow.

# Automatic-flow check — 2026-11-06

Version 0.3 replaces the manual viewer with one video chooser. Selecting a clip
runs complete local analysis automatically, or opens the matching verified cached
result. No phase or side selection is used. Technical controls are collapsed.

Real development clip: 367 frames, 14.68 seconds, 1920×1080. Whole-clip processing
took 39.41 seconds. Result: results/20261106T174259_282392Z_926eef/.
Overhead-motion evidence was recorded at frame 324 / 12.96 seconds. The report
explicitly labels this a possible serve or smash, using an unvalidated pose
heuristic. No forehand/backhand classifier or personalized fault diagnosis exists.
Suggested serve practice and resource links are conditional, general education.

The automatic upload viewer is also exercised through Streamlit AppTest with the
real clip and its cached result, including no radios, selectors or numeric inputs.
A cache return-path inconsistency discovered in the smoke check was fixed by
normalizing paths before lookup; relative/absolute calls now return the same path.

Tests include complete-clip flags, saved feedback, no synthetic coaching,
unknown-stroke fallback, sustained overhead evidence, and one-input UI startup.
Additional labeled real strokes, validated coaching rules and held-out evaluation
remain required for trustworthy stroke-specific correction.

Historical verification records follow.

# Whole-body development check — 2026-11-06

This update supersedes the earlier no-footage status below. One real local serve
clip was available in data/, SHA-256 `1df0e256c88988606f9eebb13e70612448be2af450c70edef413a078196a5c8d`.
It was used for development, never designated held-out. The same production
pipeline analyzed its full 14.68 seconds (367 frames at 25 fps, 1920×1080), with
manual preparation 11.8–13.3 seconds. Processing took 38.96 seconds.
Saved output: results/20261106T172416_248062Z_af43ad/.

Valid tracking-gated measurements: left knee 356/367; right knee 210/367;
left elbow 340/367; right elbow 66/367; trunk lean 367/367;
shoulder tilt 357/367; hip tilt 309/367. These are coverage counts, not accuracy.
The preparation key frame at source frame 326 / 13.04 seconds was visually
reviewed: full-body connections are visible, and the uncertain right knee is
marked with an amber cross without connecting uncertain limbs.

Synthetic tests cover independent joint withholding, projected signed axes,
legacy observation loading, playback/preparation bounds and all-metric CSV rows.
Viewer startup and saved-run navigation are checked through Streamlit AppTest.
Old saved runs retain their single-knee overlay and are explicitly labeled legacy.

Additional real clips, a reserved held-out clip, complete frame-by-frame human
review, and an offline presentation rehearsal are still required. No technique
score, true 3D rotation, ball/racket detection or coaching correction was added.

---
Historical initial verification record follows.

# Verification record — 2026-11-05

## Verified locally

- Apple Silicon Mac, Python 3.12.4; MediaPipe Tasks 0.10.32 installed and exercised.
  Exact dependency versions/hashes are in `uv.lock`; `uv sync --locked --offline`
  succeeds using the local cache. Only one OpenCV distribution is installed.
- **29 tests passed in 4.15 seconds** in the final full suite with normal Mac
  desktop graphics access. Lint checks passed for source, tests, scripts and UI.
- Geometry: straight/right-angle fixtures, non-square image aspect correction,
  missing/multiple poses, short/degenerate limbs, low visibility/presence,
  out-of-frame points, anatomical side selection and invalid configurations.
- Missing observations stay null/empty with reasons; no numeric stand-in for a
  missing measurement. Invalid validity/value combinations fail validation.
- Timing: variable-rate H.264 round trip including final frame duration,
  nonzero source PTS origin, selected-segment timing, frame counts and CSV
  alignment. Missing, duplicate or reversed timestamps are explicitly rejected.
- Errors: local path/file errors, corrupt video, rotation metadata, non-square
  pixels, changing resolution, missing final duration and invalid segment bounds.
- Reliability: simulated inference failure leaves no completed/partial run;
  tampered saved CSV is detected; JSON schema and artifact hashes are checked.
- Actual pretrained model: synthetic blank-video end-to-end test, plus separate
  worker test confirming no duplicate native-library warning. The parent process
  does not import MediaPipe/OpenCV. No mock poses are available in production.
- Streamlit automated startup/navigation tests passed. Browser check exercised
  local path selection, explicit interval/side confirmation, synthetic role,
  fresh actual inference, success state, saved runs, videos, timeline and notes.
  Narrow/landscape layout smoke checks were performed; no full assistive-tech,
  dark-mode or OS text-scaling certification is claimed. Light theme is the POC
  baseline. A screenshot is saved in `viewer-preview.jpg`.

## Measured synthetic runs — not tennis evidence

The final command-line smoke used 30 synthetic blank/text frames, 640×360, 1 second.
Actual pretrained inference withheld all 30 measurements (`no_pose`). Processing
time recorded in JSON: **1.294 seconds**, including local worker startup and export
verification. The same flow run through the browser completed in **about 2.7
seconds**. These are smoke measurements, not a real-time or tennis-performance
claim. CPU load, resolution, clip length and model tracking can change timing.

Latest browser-verified saved run:
`results/20261105T191750_500327Z_b84233/`.
Earlier synthetic runs are also labeled and retained; none use real serve footage.

## Actual platform issues found and addressed

1. Machine default was Python 3.14; created an isolated Python 3.12 environment.
2. MediaPipe pulls OpenCV contrib; removed the competing standard OpenCV package.
3. MediaPipe preprocessing needs a macOS OpenGL context even with CPU delegate.
   Restricted execution failed; normal desktop access passed. Launch normally
   using `sh launch.sh`, not in a graphics-restricted background environment.
4. OpenCV and PyAV's native libraries collided in one process. Moved inference
   into a local pipe-connected worker and used Pillow for parent-side annotation;
   the dedicated native-isolation test passes.
5. Restricted execution cannot open the Streamlit listening socket. Normal local
   execution works, bound exclusively to `127.0.0.1` with telemetry disabled.

## Still pending — requires supplied footage

No real clips have been supplied, downloaded, or analyzed. There is no evidence
yet that the model tracks the requested serve views well enough for meaningful
measurements. Do not call the POC validated or presentation-ready for tennis.

| Clip | Role | Input hash | Manual interval/side | Tracking review | Timing | Outcome |
|---|---|---|---|---|---|---|
| Pending 1 | Development | Pending | Pending | Pending | Pending | Pending |
| Pending 2 | Development (if 3 clips) | Pending | Pending | Pending | Pending | Pending |
| Pending final | Held-out, reserved before review | Pending | Pending | Pending | Pending | Pending |

Freeze code/model/gates after development review. Apply the same pipeline to the
reserved clip without clip-specific code. Trace estimates and withheld gaps to
actual frames, inspect occlusion and side swaps, and document failures honestly.
Rehearse saved and fresh flows offline with the supplied clips. Formal offline
rehearsal with the machine's network disconnected remains pending; runtime code
uses local files/pipes only and never initiates model downloads automatically.
