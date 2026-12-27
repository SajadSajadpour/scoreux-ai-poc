# Anna lesson evaluation — 2026-11-06

The downloaded lesson is 732.53 s, 1920×1080, downloaded 30 fps. Source hash is
recorded in data/prepared/anna/source.json. Full-frame sequences visibly labeled
BEFORE and AFTER occur near the end; the split-screen replay is excluded.
Cuts preserve source timing with no crop/resize or speed reconstruction:

- BEFORE: source 706–713 s, data/prepared/anna_before_slow/clip.mp4
- AFTER: source 714–721 s, data/prepared/anna_after_slow/clip.mp4

Both are seven seconds / 210 frames, labeled slow motion as presented. These are
source-editor labels, not independent proof of a diagnosed fault or perfect
correction. No exact coach quote was assigned: the public transcript export was
unavailable. Original sound remains in the untouched source lesson; prepared clips
are silent like the existing exports. Source 2.mp4 remains reserved/unopened.

## Actual unchanged-pipeline results

| Source label | Processing | Left/right knee coverage | Left/right elbow coverage | Complete estimated sequences |
|---|---|---|---|---|
| BEFORE | 16.72 s | 42.9% / 100% | 32.9% / 93.3% | 0 |
| AFTER | 16.68 s | 72.9% / 100% | 47.1% / 69.0% | 0 |

Neither clip had multiple-pose frames. Trunk coverage was 100% in both. Pose
outputs and exports completed; the phase heuristic did not establish complete
sequences in either clip. This new performer/movement exposes generalization and
visibility limitations of the estimator. It does not establish that either serve
was incorrect, or that changes in tracking coverage represent improved technique.
No stage thresholds were retuned against this pair. These are development
challenge examples, not the reserved holdout or validated correction labels.

The report previously recommended a clearer recording whenever phases failed.
It now distinguishes adequate body tracking with unresolved stages and states
that this can be an algorithm limitation. It does not tell the user to alter
technique to match the detector. A regression test covers that behavior.

52 non-model tests passed after the message fix. Actual pose inference on both
new clips completed; pose model/filter code was unchanged. Native-model test
suite was not separately rerun. Saved checkpoint/provenance and derived text/JSON
reviews are under data/prepared/anna and each prepared clip folder.

## What this changes in the work plan

Before adding a bad/good technique verdict, manually annotate these sequences
and review the coach's stated correction from the original lesson. Define
observable evidence, including racket/ball needs, for that specific correction.
Then extend/test stage estimation on varied beginner patterns and partial
visibility, retaining unknown phases instead of forcing matches. Assess at least
one matched before/after example and additional unseen players separately.
The current POC cannot yet demonstrate reliable before/after coaching on this pair.
