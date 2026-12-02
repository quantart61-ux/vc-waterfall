#!/usr/bin/env bash
# Mutation check: each mutation breaks the code in one known way; the tests MUST go red.
# A mutation whose pattern is missing is an error (it would "pass" without testing anything).
set -uo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python3}
W=src/vc_waterfall/waterfall.py; M=src/vc_waterfall/model.py
MUTATIONS=(
  "$W|for rank in sorted({s.seniority for s in table.series}):|for rank in [None]:|seniority ignored"
  "$W|tier = [s for s in table.series if s.seniority == rank and s.name not in converted]|tier = [s for s in table.series if s.name not in converted]|all paid pari passu"
  "$W|if _payouts(table, flip, cash)[s.name] > now:|if _payouts(table, flip, cash)[s.name] >= now:|converts on a tie"
  "$W|if _payouts(table, flip, cash)[s.name] > now:|if False:|never converts"
  "$W|room[s.name] = None if s.cap is None else max(s.invested * s.cap - pref[s.name], Fraction(0))|room[s.name] = None|cap ignored"
  "$W|        elif s.participating:|        elif False:|participation ignored"
  "$W|for k in order[:rest]:|for k in order[:0]:|cents not rebalanced"
  "$M|if isinstance(x, bool) or isinstance(x, float):|if isinstance(x, bool):|floats accepted"
)
# a leftover .orig means an earlier run was killed mid-mutation: the source may still be mutated
if find src -name '*.orig' | grep -q .; then echo "leftover *.orig in src: restore it first"; exit 2; fi
current=""
restore() { [ -n "$current" ] && [ -f "$current.orig" ] && mv "$current.orig" "$current"; }
trap 'restore; exit 3' INT TERM PIPE HUP
trap 'restore' EXIT
fail=0
before=$(find src -name '*.py' -type f -print0 | sort -z | xargs -0 sha256sum)
for m in "${MUTATIONS[@]}"; do
  IFS='|' read -r file old new label <<< "$m"
  current=$file; cp "$file" "$file.orig"
  "$PY" - "$file" "$old" "$new" <<'PYEOF' || { echo "INVALID mutation (pattern not found once): $label"; fail=1; mv "$file.orig" "$file"; continue; }
import sys, pathlib
p = pathlib.Path(sys.argv[1]); s = p.read_text()
if s.count(sys.argv[2]) != 1: sys.exit(1)
p.write_text(s.replace(sys.argv[2], sys.argv[3]))
PYEOF
  "$PY" -m pytest -q -x >/dev/null 2>&1; rc=$?
  case $rc in            # only "tests ran and some failed" (1) counts as killed
    1) echo "killed:   $label";;
    0) echo "SURVIVED: $label"; fail=1;;
    *) echo "ERROR (pytest exit $rc, not a test failure): $label"; fail=1;;
  esac
  mv "$file.orig" "$file"; current=""
done
after=$(find src -name '*.py' -type f -print0 | sort -z | xargs -0 sha256sum)
[ "$before" = "$after" ] || { echo "source not restored"; fail=1; }
[ $fail -eq 0 ] && echo "ALL_MUTATIONS_KILLED"
exit $fail
