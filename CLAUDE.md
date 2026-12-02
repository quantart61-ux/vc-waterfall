# CLAUDE.md: vc-waterfall

1. Honesty: state only what you ran; say "not run"; label guesses "hypothesis".
2. Money is exact (`fractions.Fraction`); floats, NaN and Inf are refused, never turned into a number.
3. Every behaviour change: a test that fails without it; `scripts/mutate.sh` must kill every mutation.
   Never weaken, skip or delete a test to make CI pass.
4. Done = `scripts/check.sh` prints `=== ALL_CHECKS_PASSED ===` and CI is green; show the output.
5. Work on a branch, open a pull request, merge it (squash) only when every check is green.
   Never push to `main` directly, never force push.
6. Judge every run by its exit code, not by grepping a summary line.
