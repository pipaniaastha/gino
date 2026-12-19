# The chosen v3, fixed before the ICMH run

Written on 19 Dec 2026, after development and **before** v3 was run on any ICMH video. Code: `eval/v3_counter.py`.

## What v3 does

v2 counts anywhere in the picture. In the clinic videos it often locked on to something slower than the child.

1. **Chest box.** v3 counts only inside the app's guide box (`.guide` in `web/styles.css`) and one wider box. Both are cut out before shrinking the video, so the chest is seen in finer detail.
2. **Three kinds of motion** in each box: all motion, motion relative to the neighbouring skin (removes rocking), and stretching of the skin.
3. **Agreement.** All six counts must lie within 5 breaths/min. If the guide box has no clear rhythm, the chest is not in it, and the wider box's three counts must agree instead. Otherwise the result is INCONCLUSIVE.

All other settings are v2's, including the quality limit of 0.45. The agreement range was not tuned.

## Development results

Community Clinic and Upazila Health Complex (195 videos, 42 fast-breathing children), AIR S01-S08 and noise clips.

| Check | Limit | v2 | v3 | Pass |
| --- | --- | --- | --- | --- |
| Fast children called NOT_FAST | fewest | 10 | 1 | yes |
| Fast children flagged (FAST or BORDERLINE) | | 19 of 42 | 30 of 42 | |
| Clinic videos with no answer | | 28.7% | 19.0% | |
| Clinic average error | | 5.09 | 1.87 | |
| Clinic false FAST | no new | 1 | 1 | yes |
| AIR average error | at most 1.1 | 0.91 | 1.00 | yes |
| AIR with no answer | at most v2 + 5 points | 22.6% | 16.2% | yes |
| AIR false FAST, at ages 1, 6 and 24 months | none | 0 | 0 | yes |
| Noise clips answered (100 random motion, 24 still pictures with camera noise) | about 0% | 0% | 0% | yes |

At 24 months v3 calls one AIR video FAST. That is correct: the label is 44 and the limit is 40.

Development clinics, specificity:

| Way of counting | v2 | v3 |
| --- | --- | --- |
| Answered videos, BORDERLINE counts as flagged (**headline**) | 95.5% (105/110) | 91.3% (116/127) |
| All videos, BORDERLINE counts as flagged | 68.6% (105/153) | 75.8% (116/153) |
| Answered videos, only FAST counts as flagged | 99.1% (109/110) | 99.2% (126/127) |
| All videos, only FAST counts as flagged | 71.2% (109/153) | 82.4% (126/153) |

## What else was tried

- **Choice of cells:** the largest connected patch instead of the strongest 2%. No better.
- **Box sizes:** guide box, enlarged guide box, wide box, and the guide area of the uncropped flow. One box alone missed 1 to 5 fast children.
- **Competing rhythms:** refusing NOT_FAST when a second count above 30/min says FAST. It refused more videos and caught nothing extra once the boxes had to agree.
- **Six-way agreement without the fallback:** 0 missed on the clinics, but 41% of the first 150 AIR videos had no answer, because the baby is not in the box.
- About 10 fallback rules were compared. Choosing the best of many makes development numbers look better than they are. Only the ICMH run is a fair test.

## The ICMH run

Institute of Child & Mother Health: 137 videos, 42 fast. One run, then no changes.

v3 replaces v2 in `core/` only if **both** hold on ICMH:

1. fewer fast children called NOT_FAST than v2's 10;
2. specificity not lower than v2's 98.4% (61/62), counted the headline way: answered videos, BORDERLINE counts as flagged. The other ways are reported too, but do not decide.

Rule 2 was pinned down knowing that v3 does worse on this measure in development. It is the measure used in `summary_final.md`, so it was kept.

## What had already been seen

- v2 was run on all of ICMH in the final test, so its v2 results were known.
- The 10 ICMH misses of v2 were looked at for diagnosis: their v2 settings were varied and the rates they gave were read. That showed "a slower rhythm wins", which motivated v3. No v3 code was run on them.
- Synthetic stress set: the header and first 4 rows of `stress_labels.csv` and part of its generator were read by accident while avoiding a file clash. No clip was opened or run, and nothing in v3 uses it.
