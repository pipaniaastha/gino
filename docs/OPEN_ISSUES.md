# Open issues

## 1. Something slow in the picture can still be counted instead of the child

- **What happens:** when the phone or the adult moves 20 to 30 times a minute, the counter can lock on to that and say NOT_FAST.
- **How often:** much less since v3, which looks only inside the chest box. On the held-out hospital, misses fell from 10 to 3 of 42 fast-breathing children. They have not reached zero.
- **What helps:** rest the phone on something, and fill the box with the chest and belly.
- **Details:** `eval/summary_v3.md`.

## 2. A perfectly regular 60 breaths per minute is INCONCLUSIVE

The safeguard against on-screen clocks rejects a steady one-second beat. Real breathing varies, so this should be rare, and the error is on the safe side.

## 3. Web push is not built

Alerts are email (SNS) and the in-app Family screen.
