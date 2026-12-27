# Local presentation workflow

1. Obtain 2–3 normal-speed clips, each with a complete serve and one player:
   fixed side view, full body visible, stable lighting. Store locally in `data/`
   or use a local path. Do not import footage from unrelated projects.
2. Before looking at results, designate one clip as held-out and record its
   filename/hash in the validation record. Use only the other clips for deciding
   whether tracking quality and gates are usable. Do not tune against held-out.
3. For each development clip, watch the original. Manually mark preparation
   start/end and visible anatomical knee. Record the reason for the selection.
   Run the identical pipeline; inspect overlays against the actual body, gaps,
   occlusion, side swaps and the maximum-estimate key frame. A high coverage
   percentage alone is not a pass. Stop measurement interpretation if tracking
   is unreliable, even if the model reports confidence.
4. Freeze code version/model/gates before running the reserved clip. If a change
   follows its result, disclose that it is no longer an untouched holdout.
5. Check saved JSON, CSV, videos and key frames. Record processing times and
   tracking observations per clip. Build a rehearsal around the saved runs.
6. Before presenting, launch locally and rehearse with internet disconnected.
   Show the manual interval, original/annotated segment and timestamp alignment,
   withheld gaps, and limitations. Players are independently controlled. Use
   **Saved runs** for reliable playback; fresh inference can be demonstrated
   separately with measured elapsed time. Keep the original files unchanged.
7. Never describe the synthetic blank smoke run as a serve analysis. It exists
   only to exercise the application before clips arrive. No technique score,
   diagnostic accuracy, racket contact, or automatic phase claim is supported.

The initial 3–5 day estimate was bounded feasibility effort, not a promise of
validated tracking without videos. Clip arrival and quality determine the next
checkpoint. A successful engineering smoke test does not close that checkpoint.
