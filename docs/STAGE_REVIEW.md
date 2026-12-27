# Automatic stage review — report 2.0 / pose heuristic 1.0

Implemented 2026-11-06. The main one-upload flow now estimates complete serve-like
pose sequences and shows four stage key frames, stage-specific findings and one
written practice focus. Existing actual inference results are reused; neither
model weights nor pose filtering were changed. Reserved 2.mp4 remains untouched.

## Method and scope

This is an unvalidated pose heuristic, not a trained serve/phase classifier.
Ordered cues: opposite arm elevation, estimated swing-arm flexion followed by an
overhead wrist reach, then a lowered arm. Wrist elevation is measured vertically
relative to its shoulder in projected torso-length units, using pixel-corrected
shoulder/hip midpoints. Points must pass existing visibility, presence, bounds
and temporal filtering checks. Candidates require an observed rise and lowering;
static/incomplete cycles and confidence gaps over 0.2 seconds are rejected.

Thresholds: reach elevation >=0.45 torso lengths; prior opposite-arm elevation
>=0.5 within 2 seconds; earlier arm below -0.25; elbow flexion <=60 degrees at the
reach candidate. Maximum search lookback 4 seconds and recovery search 2 seconds.
Recovery marker is no earlier than 0.25 seconds after reach. Preparation must have
at least 0.12 seconds of visible lead-in. Duplicate reaches within 0.6 seconds are
suppressed. These times refer to uploaded playback, not reconstructed real time.
No per-clip branch or filename is used in the estimator.

Preparation marker: 0.3-second lead-in to opposite-arm rising cue. Loading interval:
rising cue through strongest observed swing-arm elbow bend. Upward interval:
that bend through overhead reach. Recovery: reach through observed arm lowering.
These are provisional names/intervals; true onset and loading can differ. Overhead
reach is not established ball–racket contact. Contact is explicitly unconfirmed.
Serve vs smash and anatomical side assignment remain unvalidated.

Loading knee values require >=70% valid samples in the interval and at least three
adjacent valid samples. A three-sample median selects a robust loading observation.
The more consistently tracked knee is used; tied coverage chooses the larger
robust observed loading bend. The same knee's valid angle at reach is compared.
Recovery maxima are never used as loading values. If loading geometry is missing,
leg findings are withheld. A selected complete sequence (longest observed duration)
is used for the headline review; all detected sequences are retained in JSON.
Multiple sequences can include edited replays, not necessarily independent serves.

The practice text references actual loading/reach values and explains a comfortable
continuous service-action drill. It is labeled a provisional practice cue, not a
diagnosed fault or prescribed ideal joint angle. No speed, spin, racket trajectory,
contact frame or actual coaching accuracy claim was added.

## Development checks

Two actual downloaded side-view clips were checked with unchanged pose outputs:

| Clip | Preparation | Loading | Upward swing | Recovery | Right knee loading → reach |
|---|---|---|---|---|---|
| Flat side, slow motion | 2.25–2.58 s | 2.58–3.92 s | 3.92–4.25 s | 4.25–4.50 s | about 23° at 3.83 s → 1° at 4.25 s |
| Slice side, slow motion | 1.12–1.46 s | 1.46–3.04 s | 3.04–3.29 s | 3.29–3.58 s | about 21° at 2.83 s → 8° at 3.29 s |

Key frames were visually inspected. These are development sanity checks, not
independent phase/contact ground truth. Parameters were developed using these
clips; held-out and normal-speed evaluation remain pending. Do not infer true
elapsed phase durations from the slowed footage.

51 non-model tests pass, including synthetic ordered-phase behavior, explicit
contact abstention, incomplete/static-motion abstention, confidence gaps, invalid
loading-data withholding, and exclusion of the synthetic recovery knee maximum.
Model inference code was unchanged; the two native-model tests were not rerun.
Streamlit AppTest verified the real saved demo stage cards and no added phase
selectors. The local browser displayed the four labeled stages, findings and
practice cue. Screenshot: stage-demo-preview.jpg.

Reports are downloadable as text and JSON. Development reports are saved under
respective data/prepared/*/stage_review_v2.json and .txt. Their source video hashes,
frames, playback times, review version and phase method version preserve traceability.
Original result manifests are unchanged. Existing annotated video overlays still
show full-clip body tracking; phase cards are generated separately from saved data.

Open http://127.0.0.1:8502/?demo=flat-side for the currently running demo, or restart
with sh launch-demo.sh. A different uploaded file overrides the saved demo.
