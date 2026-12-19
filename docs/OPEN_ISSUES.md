# Open issues

## 1. Something slow in the picture can still be counted instead of the child

- **What happens:** when the phone or the adult moves 20 to 30 times a minute, the counter can lock on to that and say NOT_FAST.
- **How often:** much less since v3, which looks only inside the chest box. On the held-out hospital, misses fell from 10 to 3 of 42 fast-breathing children. They have not reached zero.
- **What helps:** rest the phone on something, and fill the box with the chest and belly.
- **Details:** `eval/summary_v3.md`.

## 2. A perfectly regular 60 breaths per minute is INCONCLUSIVE

The safeguard against on-screen clocks rejects a steady one-second beat. Real breathing varies, so this should be rare, and the error is on the safe side.

## 3. One clip in three gets no answer in difficult scenes

v3 refuses when its counts disagree: 34% of videos at the held-out hospital and 33% of the synthetic stress clips. With a swaying phone it was 60%. This is safer than a wrong answer, but the user has to record again. See `eval/summary_stress.md`.
