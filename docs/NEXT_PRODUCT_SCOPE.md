# SCORE-UX: stroke understanding and verbal coaching

Status: agreed target requirements captured 2026-11-06. These capabilities are not
implemented or validated by recording this scope. Current baseline remains local,
automatic full-clip pose analysis with stabilization, projected angles, provisional
overhead-motion detection, and general learning resources.

## User experience

Choose video → automatic complete analysis → annotated playback → up to three
prioritized coaching findings. No phase, body-side, metric or stroke selection in
the normal flow. Multiple strokes must be separated into timestamped events.
Unknown or ambiguous events remain unknown rather than forcing a label.
Each supported finding explains in plain language:

1. What happened and at which timestamp.
2. Why that observation matters for this stroke.
3. What to change, with a concrete movement cue.
4. How to practise it, with simple drill steps.
5. What improvement to look for in the next recording.

Video lessons support this explanation; they do not replace it. Provide written
coaching first, then optional local text-to-speech playback of that same grounded
text. Do not automatically speak or upload the recording to a voice service.
Do not infer player level, goals, handedness, pain or injury from appearance.
Use a one-time optional player profile when that information materially changes
coaching. Without it, label suggestions as observation-specific rather than
fully individualized to the player's history.

## Recognition scope

Initial major classes: serve, overhead smash, forehand groundstroke, backhand
groundstroke, forehand volley, backhand volley. Explicit unknown/non-stroke class.
Extend validated labels to slice, lob, drop shot, return of serve and one-/two-hand
backhands using annotated examples. Define these as attributes where they overlap
(e.g. a return can also be a forehand slice), not mutually exclusive classes.
Spin variants are not established solely from body pose. “Every stroke” is a
coverage goal, not a guarantee for arbitrary footage.

Requires a temporal stroke model evaluated on local side/rear practice footage,
with player-disjoint train/development/test data and licensed model weights/data.
Do not present the existing wrist-height heuristic as that trained classifier.
Report event-level precision/recall, confusion (especially serve vs smash), unknown
rejection and confidence calibration. Reserve clips before tuning.

## Phases, ball and racket

Separate event recognition from phases. Use stroke-specific phase definitions:
preparation, forward/upward swing, contact interval and follow-through/recovery.
Ground truth needs coach-reviewed timestamp/frame labels, including ambiguous
contact. Return a contact interval/uncertainty when a single frame cannot be
resolved. Body-pose extrema alone do not establish ball–racket contact.

Evaluate a temporal small-ball detector/tracker and a racket detector with racket
orientation/keypoints where visible. Candidate ball-tracking research: TrackNet
(https://arxiv.org/abs/1907.03698). Research results on broadcast footage do not
prove performance on the present side-view practice clip. Inspect actual model,
weights and dataset licenses and benchmark locally before choosing a dependency.
No racket/ball coordinates may be fabricated when occluded. Record missing,
estimated and directly observed detections distinctly. Test motion blur, small
balls, static spare balls, occlusion and multiple people. Compare event timing
against unsmoothed detections as filtering can shift apparent contact.

## Coaching engine

A language model must not invent technical faults from a video summary. Findings
must originate from reviewed, stroke- and phase-specific observation rules or a
validated assessment model, with supporting measurements and quality gates.
A language model may explain those findings; it must not raise their certainty.

Each finding requires: stroke/event ID, phase, evidence frame/time interval,
required visible landmarks/objects, observed quantity, uncertainty, applicable
capture/profile conditions, rule/version/source, plain-language explanation,
correction steps, practice drill, expected observable improvement, and priority.
Rules abstain when evidence or capture conditions do not support them. Record
positive supported observations as well as issues. No forced set of faults per clip.

Coach review is needed to define which deviations warrant correction and which
are legitimate styles. Evaluate false corrections and coach agreement on held-out
clips. Racket grip, ball placement, spin and contact require their own visible
object evidence; pose alone cannot verify them. Avoid universal ideal-angle
thresholds and diagnoses of injury or pain. Keep explanations concise on screen.

## 3D, rotation, speed and accuracy

Single-camera inferred 3D can be offered as an explicitly estimated visualization.
It is not measured ground-truth body rotation. Record the camera/reference frame,
rotation convention and observability. Body-segment orientation is not itself a
validated anatomical joint rotation or a biomechanical assessment.

For calibrated multi-view measurement, define a separate local capture workflow:
synchronized cameras with overlapping views, intrinsics/lens distortion, camera
poses, physical scale and synchronization validation. Then reconstruct landmarks
and ball trajectories, compute segment frames, quantify uncertainty and validate
against a reference. Two views are a starting point, not an accuracy guarantee.
Low frame rate/blur can still make contact and ball speed unobservable.

Serve speed requires timed ball displacement in metric coordinates and an explicit
quantity (e.g. post-impact speed over a stated interval). A court-plane homography
alone is insufficient for the ball's airborne 3D path. Validate against radar or
another appropriate reference before making accuracy claims. Where depth/scale
is unavailable, withhold km/h rather than converting pixel speed into a number.

Biomechanical accuracy is an evaluation outcome, not a feature switch. Define
rotation/angle/speed error metrics, required reference recordings, view/task range
and acceptable error before claiming it. OpenCap illustrates multi-camera capture
and validation, but its hosted workflow is not an approved dependency for this
local-only project: https://doi.org/10.1371/journal.pcbi.1011462 .
MediaPipe world-landmark output alone does not validate sport-specific accuracy:
https://ai.google.dev/edge/api/mediapipe/python/mp/tasks/vision/PoseLandmarkerResult .

## Implementation order and completion gates

1. Capture/data protocol and labeled evaluation set: stroke taxonomy, phase/contact
   definitions, object labels, player-separated held-out examples and provenance.
2. Local stroke-event recognition and major-class classifier: evaluated serve vs
   smash and forehand/backhand distinctions, explicit unknown behavior.
3. Ball/racket inference and phase/contact timing: measured object precision/recall,
   track gaps and event timing error; preserve timestamps and missing data.
4. Evidence-backed coaching: start with reviewed rules for well-observed serves,
   then expand stroke by stroke. Ship written cue + drill + evidence first;
   optional local speech reads the same text. Measure erroneous corrections.
5. Estimated 3D visualization and separate calibrated multi-view measurement mode.
   Validate rotations and serve speed against reference measurements.
6. End-to-end local/offline rehearsal: one-upload workflow, resource/memory/runtime
   bounds, cache invalidation, safe complete exports and saved narration/feedback.

No cloud deployment, remote video inference, unapproved uploads or external sharing.
Assess local Mac runtime and any training hardware needs before selecting heavier
models. Installation/model downloads may need internet; normal inference remains
local. Keep personal projects/IP and proposal documents separate.
