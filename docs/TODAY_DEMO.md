# Stage-based review update

The current demo now includes automatic pose-based stage estimates, four key
frames and stage-specific observations with a provisional written practice cue.
See docs/STAGE_REVIEW.md (or STAGE_REVIEW.md from this docs folder) for method,
test evidence and limitations. Contact remains unconfirmed. Open
http://127.0.0.1:8502/?demo=flat-side . Existing inference caches are reused.

Earlier notes below describe the previous presentation version.

# Today's local demonstration

Open http://127.0.0.1:8502/?demo=flat-side . The server is started for this session.
To start again later, run `sh launch-demo.sh` from the project folder, then open
that URL. Ordinary upload mode is http://127.0.0.1:8502/ . No external deployment.

The demo opens a real, pre-recorded, slow-motion development clip and the matching
checksum-verified inference result. It does not silently use a different input
or pretend to be a live camera. Selecting an uploaded file takes precedence over
the demo query parameter and runs/opens that file's own analysis.

Show the full-body replay, three timestamped observations, automatically selected
highlight and written three-step practice suggestion. The main page no longer
leads with all seven angle ranges, heuristic terminology or long resource lists.
Supporting resources and technical tables are collapsed. The review can be saved
as plain text. No fake technique score, ideal-angle threshold or fault was added.

The findings describe actual recorded pose measurements: an overhead-arm cue,
the largest visible bend on a consistently tracked knee, and the largest visible
bend on a consistently tracked elbow. These maxima cover the clip, including
recovery, and must not be described as loading/contact measurements. The knee
highlight is the evidence frame for that observed maximum, not a detected phase.
Practice guidance remains general serve education, explicitly not a detected
individual fault. Full stroke/phase recognition and personalized correction are
still unfinished product requirements.

Verified: 47 non-model tests passed; report evidence/withholding/synthetic behavior
has dedicated tests. Model code was unchanged and native inference tests were not
repeated for this presentation change. Streamlit AppTest checked the saved real
demo result and absence of radios, metric selectors and numeric inputs. Browser
inspection verified the displayed findings and both six-second videos at ready
state 4 with no media errors. A preview is saved in demo-review-preview.jpg.

The review formatter has its own version (1.0), so existing actual inference/cache
results can be reused without recomputing the pose model or rewriting manifests.
The reserved source 2.mp4 remains untouched.
