from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .model import CapTable, Series, money

COMMON = "Common"


@dataclass(frozen=True)
class Result:
    payouts: dict[str, Fraction]          # exact amounts per class ("Common" + each series)
    converted: frozenset[str]             # series that converted to common
    proceeds: Fraction

    def cents(self) -> dict[str, int]:
        """Payouts in whole cents that still add up EXACTLY to the proceeds (largest remainder)."""
        total = round(self.proceeds * 100)
        floors = {k: (v * 100).numerator // (v * 100).denominator for k, v in self.payouts.items()}
        rest = total - sum(floors.values())
        order = sorted(self.payouts, key=lambda k: (-(self.payouts[k] * 100 - floors[k]), k))
        for k in order[:rest]:
            floors[k] += 1
        return floors


def _pay_preferences(table: CapTable, converted: frozenset[str], cash: Fraction) -> tuple[dict[str, Fraction], Fraction]:
    paid = {s.name: Fraction(0) for s in table.series}
    for rank in sorted({s.seniority for s in table.series}):
        tier = [s for s in table.series if s.seniority == rank and s.name not in converted]
        need = sum((s.preference for s in tier), Fraction(0))
        if need == 0:
            continue
        give = min(cash, need)
        for s in tier:
            paid[s.name] = give * s.preference / need
        cash -= give
    return paid, cash


def _share_residual(table: CapTable, converted: frozenset[str], pref: dict[str, Fraction], cash: Fraction) -> dict[str, Fraction]:
    """Pro rata by shares among common, converted series and (non-converted) participating series;
    a capped participating series stops at its cap and the excess goes to the others."""
    holders: dict[str, Fraction] = {COMMON: table.common_shares} if table.common_shares > 0 else {}
    room: dict[str, Fraction | None] = {COMMON: None}
    for s in table.series:
        if s.name in converted:
            holders[s.name], room[s.name] = s.shares, None
        elif s.participating:
            holders[s.name] = s.shares
            room[s.name] = None if s.cap is None else max(s.invested * s.cap - pref[s.name], Fraction(0))
    got = {k: Fraction(0) for k in holders}
    active = {k for k in holders if room.get(k) is None or room[k] > 0}  # type: ignore[operator]
    while cash > 0 and active:
        shares = sum((holders[k] for k in active), Fraction(0))
        per_share = cash / shares
        capped = [k for k in active if room.get(k) is not None and holders[k] * per_share >= room[k] - got[k]]  # type: ignore[operator]
        if not capped:
            for k in active:
                got[k] += holders[k] * per_share
            cash = Fraction(0)
            break
        for k in capped:                       # fill the capped ones, then share what is left again
            give = room[k] - got[k]            # type: ignore[operator]
            got[k] += give
            cash -= give
            active.discard(k)
    if cash > 0:                               # everyone capped and nobody else: nothing absorbs it
        raise ValueError("proceeds exceed what the cap table can absorb (all holders capped, no common)")
    return got


def _payouts(table: CapTable, converted: frozenset[str], proceeds: Fraction) -> dict[str, Fraction]:
    pref, rest = _pay_preferences(table, converted, proceeds)
    share = _share_residual(table, converted, pref, rest)
    out = {COMMON: share.get(COMMON, Fraction(0))}
    for s in table.series:
        out[s.name] = pref[s.name] + share.get(s.name, Fraction(0))
    return out


def distribute(table: CapTable, proceeds: object, max_rounds: int = 1000) -> Result:
    """Split exit proceeds. Each series that may gain by converting (non-participating, or capped
    participating) converts exactly when that pays it more, given what the others do: the result
    is a best-response equilibrium, found by improving one series at a time (lowest preference per
    share first, the usual order in which conversion becomes worth it)."""
    cash = money(proceeds)
    convertible = sorted((s for s in table.series if s.can_convert_for_gain), key=lambda s: (s.preference / s.shares, s.name))
    converted: frozenset[str] = frozenset()
    for _ in range(max_rounds):
        changed = False
        for s in convertible:
            now = _payouts(table, converted, cash)[s.name]
            flip = converted ^ {s.name}
            if _payouts(table, flip, cash)[s.name] > now:
                converted, changed = flip, True
        if not changed:
            return Result(payouts=_payouts(table, converted, cash), converted=converted, proceeds=cash)
    raise RuntimeError("no stable conversion decision found")  # not seen in tests; reported, never guessed
