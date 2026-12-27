# Learning resources checked 2026-11-06

- https://www.usta.com/en/home/improve/tips-and-instruction/national/learning-the-basics--serve.html
  General toss and throwing-motion practice guidance, not an individual diagnosis.
- https://www.tennis.com/news/articles/video-serve-fundamentals-part-1
  Yann Auzoux video lesson, linked on demand; not downloaded or embedded remotely.
- https://www.lta.org.uk/play/tennis-tips-and-techniques/
  General forehand, backhand, volley and serve learning hub for unclassified motion.

Resources are linked provisionally for overhead motion; a pose heuristic does not
establish a serve. Analysis never auto-opens these sites or uploads footage.

# Official sources checked 2026-11-05

- [MediaPipe Python setup](https://developers.google.com/edge/mediapipe/solutions/setup_python):
  platform and runtime guidance. The chosen 3.12 interpreter was tested locally,
  rather than assuming compatibility from the machine default.
- [MediaPipe 0.10.32 on PyPI](https://pypi.org/project/mediapipe/0.10.32/):
  Apple Silicon macOS wheel and Python 3.12 classifier. Pinned as the explicit
  feasibility baseline, not claimed to be the latest release.
- [Pose Landmarker Python guide](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker?tab=Python):
  VIDEO mode, timestamps, landmark semantics and options.
- [BlazePose GHUM model card](https://storage.googleapis.com/mediapipe-assets/Model%20Card%20BlazePose%20GHUM%203D.pdf):
  model use/limitations and Apache License 2.0 declaration, page 2.
- [Official full model, float16 version 1](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task).
  Download URL, runtime options and SHA-256 are recorded in `models/manifest.json`
  and copied into each result. Checksum pins the downloaded bytes; it is not a
  separate publisher signature. Model bytes are excluded from Git.
- [PyAV time documentation](https://pyav.org/docs/stable/api/time.html):
  frame PTS, time bases and encoding semantics. Actual installed PyAV 16.1.0
  was exercised with variable-rate round-trip tests.

MediaPipe library/model are Apache-2.0; consult upstream notices for their full
terms. Other dependency licenses remain upstream; no license is granted for
unrelated personal code or footage. The POC is local founder demonstration work.

UI direction uses the available UI/UX skill's dashboard, contrast, explicit
feedback, accessible labels and chart-gap guidance. Its generated enterprise
landing-page pattern was unsuitable and was not applied. System fonts avoid
external font requests; Streamlit native controls retain keyboard labels/focus.
