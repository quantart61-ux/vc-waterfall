# vc-waterfall

Who gets what when a startup is sold: a VC exit waterfall with **exact arithmetic** and tests
that check the rules for any cap table, not only a few examples.

Supports liquidation preferences with a multiple, seniority (pari passu inside a rank),
participating and non-participating preferred, participation caps, and the conversion decision:
each series converts to common exactly when that pays it more, given what the others do.

## Example

`examples/seed_to_series_b.json`: 8M common shares; Seed 1M invested (junior); A 5M invested,
participating with a 3x cap; B 12M invested at 1.5x (senior).

```text
$ PYTHONPATH=src python -m vc_waterfall examples/seed_to_series_b.json 5000000 20000000 40000000 120000000 500000000
            exit          Common            Seed               A               B  converted
    5,000,000.00            0.00            0.00            0.00    5,000,000.00  -
   20,000,000.00            0.00            0.00    2,000,000.00   18,000,000.00  -
   40,000,000.00   12,363,636.36    1,545,454.55    8,090,909.09   18,000,000.00  Seed
  120,000,000.00   74,181,818.18    9,272,727.27   18,545,454.55   18,000,000.00  A,Seed
  500,000,000.00  320,000,000.00   40,000,000.00   80,000,000.00   60,000,000.00  A,B,Seed
```

Amounts are computed as fractions and shown in cents that add up exactly to the exit
(largest-remainder rounding).

## What the tests check

- **Hand-computed cases** (`tests/test_examples.py`): preference vs conversion, the indifference
  point, participation, caps, seniority, pari passu, multiples, cent rounding, refusal of
  floats/NaN/Inf and of invalid cap tables.
- **Invariants on 2,247 random (cap table, exit) pairs, fixed seeds** (`tests/test_invariants.py`):
  payouts add up exactly to the exit; nobody gets a negative amount; no series could gain by
  changing its own conversion decision, and the decision found is one of the stable ones by
  brute force over every subset; juniors get a preference only after seniors are paid in full;
  more exit money never pays anyone less.
- **Mutation check** (`scripts/mutate.sh`): 8 deliberate bugs (ignore seniority, convert on a
  tie, ignore the cap, drop participation, skip cent rebalancing, accept floats, ...); the tests
  must catch every one. Only a real test failure counts as caught: if pytest cannot run, the
  check fails. An interrupted run restores the source.

```bash
pip install -r requirements-dev.txt
scripts/check.sh        # tests + mutations -> === ALL_CHECKS_PASSED ===
```

## Limits

- One class of common; no options pool, warrants, dividends, or per-holder breakdown.
- The conversion decision is a best-response equilibrium found by improving one series at a
  time. If that ever does not settle, the code raises an error instead of guessing (not seen in
  the tests).
- Built with an AI coding agent (Claude) under the rules in `CLAUDE.md`. Money rules are
  standard simplifications, not legal or financial advice.
