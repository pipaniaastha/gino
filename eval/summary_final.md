# Final test: AIR S09-S10 and Bangladesh

Run once on the locked counter (commit 6d21548). Nothing in `core/` or its settings was changed before or after. Data: 40 AIR videos (2 infants, 60 s each) and 332 Bangladesh videos (332 children, 84 of them breathing fast), none used for tuning.

## Result in short

- **AIR: accurate.** Average error 0.27 breaths/min on the 92.5% of videos it answered, all within 2. These are sleeping infants filmed by a fixed camera, like the tuning data, and none breathe fast.
- **Bangladesh: not good enough to rule out fast breathing.** Average error 6.15 on the 65.7% it answered. The typical error is small (median 1.0), but 24% of answers are off by more than 5.
- **Misses fast breathing.** Of 84 fast-breathing children, 26 were flagged (21 FAST, 5 BORDERLINE), 20 were wrongly called NOT_FAST and 38 were inconclusive. Sensitivity is 56.5% on answered videos and 31.0% on all.
- **FAST is usually right; NOT_FAST is not proof of safety.** 21 of 22 FAST results were correct. 20 of 186 NOT_FAST results (10.8%) were children who breathe fast.
- **Worst for the youngest and the fastest.** Average error is 13.83 under 2 months. Above 60 breaths/min the count is about 22 too low on average.
- **The confidence score does not catch these errors.** Wrong NOT_FAST answers had confidence from 0.45 to 0.81.

In all 20 missed cases the counter settled on a slow rhythm (about 20 to 33 per minute) when the true rate was 45 to 80. Both counting methods agreed on the wrong rhythm, so the agreement check did not help. The cause has not been investigated.

**GINO is a prototype. A NOT_FAST result must not be used as reassurance about a sick child.**

## How to read the numbers

- AIR uses age 6 months for every video (the dataset gives no ages) and hides the on-screen clock. Bangladesh uses each child's real age, `vep_rr` as the reference rate, and no mask.
- Earlier sensitivity figures (96.5%) came from artificially sped-up AIR clips. They did not predict performance on real fast breathing.
- The benchmark figures are the published SIRGLab results as given to us. They trained on this dataset and GINO did not. We have not checked that they were measured on the same videos or in the same way, so this is a guide, not a like-for-like comparison.
- "Raw estimates" use the counted rate even where the app would say INCONCLUSIVE.

## Counting accuracy

MAE and "within" cover answered videos only.

| Group | Videos | Answered | MAE (bpm) | Within 2 | Within 5 | Inconclusive |
| --- | --- | --- | --- | --- | --- | --- |
| AIR | 40 | 37 | 0.27 | 100.0% | 100.0% | 7.5% |
| AIR S09 | 20 | 17 | 0.31 | 100.0% | 100.0% | 15.0% |
| AIR S10 | 20 | 20 | 0.24 | 100.0% | 100.0% | 0.0% |
| Bangladesh | 332 | 218 | 6.15 | 68.8% | 76.1% | 34.3% |
| Bangladesh without borderline children | 299 | 205 | 6.11 | 69.8% | 77.1% | 31.4% |
| Bangladesh borderline children only | 33 | 13 | 6.84 | 53.8% | 61.5% | 60.6% |
| Community Clinic | 103 | 74 | 3.86 | 71.6% | 82.4% | 28.2% |
| Institute of Child & Mother Health | 137 | 79 | 8.45 | 67.1% | 69.6% | 42.3% |
| Upazila Health Complex | 92 | 65 | 5.97 | 67.7% | 76.9% | 29.3% |
| Age <2 months | 38 | 20 | 13.83 | 50.0% | 60.0% | 47.4% |
| Age 2-11 months | 134 | 86 | 7.60 | 66.3% | 69.8% | 35.8% |
| Age 12-59 months | 160 | 112 | 3.67 | 74.1% | 83.9% | 30.0% |

## Fast-breathing detection

BORDERLINE counts as flagged (the app asks for a recount). "All" also counts inconclusive videos, which are neither flagged nor cleared.

| Group | Truly fast | Sensitivity, answered | Sensitivity, all | Specificity, answered | Specificity, all | Fast called NOT_FAST | Not fast called FAST |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AIR | 0 | n/a | n/a | 100.0% (37/37) | 92.5% (37/40) | 0 | 0 |
| AIR S09 | 0 | n/a | n/a | 100.0% (17/17) | 85.0% (17/20) | 0 | 0 |
| AIR S10 | 0 | n/a | n/a | 100.0% (20/20) | 100.0% (20/20) | 0 | 0 |
| Bangladesh | 84 | 56.5% (26/46) | 31.0% (26/84) | 96.5% (166/172) | 66.9% (166/248) | 20 | 1 |
| Bangladesh without borderline children | 67 | 50.0% (20/40) | 29.9% (20/67) | 97.6% (161/165) | 69.4% (161/232) | 20 | 1 |
| Bangladesh borderline children only | 17 | 100.0% (6/6) | 35.3% (6/17) | 71.4% (5/7) | 31.2% (5/16) | 0 | 0 |
| Community Clinic | 12 | 66.7% (6/9) | 50.0% (6/12) | 98.5% (64/65) | 70.3% (64/91) | 3 | 0 |
| Institute of Child & Mother Health | 42 | 41.2% (7/17) | 16.7% (7/42) | 98.4% (61/62) | 64.2% (61/95) | 10 | 0 |
| Upazila Health Complex | 30 | 65.0% (13/20) | 43.3% (13/30) | 91.1% (41/45) | 66.1% (41/62) | 7 | 1 |
| Age <2 months | 10 | 40.0% (2/5) | 20.0% (2/10) | 100.0% (15/15) | 53.6% (15/28) | 3 | 0 |
| Age 2-11 months | 45 | 54.5% (12/22) | 26.7% (12/45) | 98.4% (63/64) | 70.8% (63/89) | 10 | 0 |
| Age 12-59 months | 29 | 63.2% (12/19) | 41.4% (12/29) | 94.6% (88/93) | 67.2% (88/131) | 7 | 1 |

## Bangladesh: every way of counting

| BORDERLINE counted as | Videos counted | Sensitivity | 95% CI | Specificity | 95% CI  |
| --- | --- | --- | --- | --- | --- |
| flagged | answered only | 56.5% (26/46) | 42.2-69.8% | 96.5% (166/172) | 92.6-98.4% |
| flagged | all, with inconclusive | 31.0% (26/84) | 22.1-41.5% | 66.9% (166/248) | 60.9-72.5% |
| not flagged | answered only | 45.7% (21/46) | 32.2-59.8% | 99.4% (171/172) | 96.8-99.9% |
| not flagged | all, with inconclusive | 25.0% (21/84) | 17.0-35.2% | 69.0% (171/248) | 62.9-74.4% |

| Reference | FAST | BORDERLINE | NOT_FAST | INCONCLUSIVE |
| --- | --- | --- | --- | --- |
| fast | 21 | 5 | 20 | 38 |
| not fast | 1 | 5 | 166 | 76 |

## Bangladesh without borderline children: every way of counting

| BORDERLINE counted as | Videos counted | Sensitivity | 95% CI | Specificity | 95% CI  |
| --- | --- | --- | --- | --- | --- |
| flagged | answered only | 50.0% (20/40) | 35.2-64.8% | 97.6% (161/165) | 93.9-99.1% |
| flagged | all, with inconclusive | 29.9% (20/67) | 20.2-41.7% | 69.4% (161/232) | 63.2-75.0% |
| not flagged | answered only | 47.5% (19/40) | 32.9-62.5% | 99.4% (164/165) | 96.6-99.9% |
| not flagged | all, with inconclusive | 28.4% (19/67) | 19.0-40.1% | 70.7% (164/232) | 64.5-76.2% |

| Reference | FAST | BORDERLINE | NOT_FAST | INCONCLUSIVE |
| --- | --- | --- | --- | --- |
| fast | 19 | 1 | 20 | 27 |
| not fast | 1 | 3 | 161 | 67 |

## Why videos were inconclusive

`ok` and `borderline` are answered videos.

| dataset | borderline | methods_disagree | ok | weak_signal |
| --- | --- | --- | --- | --- |
| AIR | 0 | 2 | 37 | 1 |
| Bangladesh | 10 | 98 | 208 | 16 |

## Next to the SIRGLab benchmark (Bangladesh)

| Measure | SIRGLab | GINO, answered | GINO, all videos |
| --- | --- | --- | --- |
| MAE (bpm) | 2.57 | 6.15 | 8.00 (raw estimates) |
| Sensitivity | 88.1% | 56.5% | 31.0% |
| Specificity | 96.8% | 96.5% | 66.9% |
| Videos answered | not stated here | 65.7% (218/332) | 100% |
| Trained on this data | yes | no | no |
