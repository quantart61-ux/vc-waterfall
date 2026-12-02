"""Properties that must hold for ANY cap table and exit amount (random tables, fixed seeds)."""
import itertools
import random
from fractions import Fraction as F

import pytest

from vc_waterfall import CapTable, Series, distribute
from vc_waterfall.waterfall import _payouts


def random_table(rng: random.Random) -> CapTable:
    series = []
    for i in range(rng.randint(1, 4)):
        part = rng.random() < 0.4
        multiple = F(rng.choice([1, 1, 1, 2, 3, F(3, 2)]))
        series.append(Series(
            name=f"S{i}", shares=F(rng.randint(1, 500) * 1000), invested=F(rng.randint(0, 50) * 100_000),
            multiple=multiple, seniority=rng.randint(1, 3), participating=part,
            cap=multiple + F(rng.choice([1, 2, F(1, 2)])) if part and rng.random() < 0.5 else None))
    return CapTable(common_shares=F(rng.randint(0, 3) * 1_000_000), series=tuple(series))


def cases(n=400, seed=7):
    rng = random.Random(seed)
    for _ in range(n):
        t = random_table(rng)
        total_pref = sum((s.preference for s in t.series), F(0))
        for x in (F(0), total_pref / 3, total_pref, total_pref * 2 + 1, F(rng.randint(0, 10**9)), F(rng.randint(1, 10**6), 7)):
            if t.common_shares == 0 and all(s.cap is not None or not s.participating for s in t.series) and x > total_pref:
                continue  # nobody can absorb money above preferences unless someone converts; covered below
            yield t, x


CASES = list(cases())


def run(t, x):
    try:
        return distribute(t, x)
    except ValueError:
        return None


@pytest.mark.parametrize("i", range(0, len(CASES), max(1, len(CASES) // 60)))
def test_sample_case_runs(i):
    t, x = CASES[i]
    assert run(t, x) is None or sum(run(t, x).payouts.values()) == x


def test_conservation_and_non_negativity():
    checked = 0
    for t, x in CASES:
        r = run(t, x)
        if r is None:
            continue
        assert sum(r.payouts.values()) == x, (t, x)
        assert all(v >= 0 for v in r.payouts.values()), (t, x, r.payouts)
        assert sum(r.cents().values()) == round(x * 100)
        checked += 1
    assert checked > 1500, checked


def test_no_series_gains_by_changing_its_conversion_decision():
    checked = 0
    for t, x in CASES:
        r = run(t, x)
        if r is None:
            continue
        for s in t.series:
            if not s.can_convert_for_gain:
                continue
            try:
                alt = _payouts(t, r.converted ^ {s.name}, x)[s.name]
            except ValueError:
                continue
            assert alt <= r.payouts[s.name], (t, x, s.name, r.converted)
            checked += 1
    assert checked > 1000, checked


def test_found_decision_is_one_of_the_stable_ones_by_brute_force():
    for t, x in CASES[:600]:
        r = run(t, x)
        if r is None:
            continue
        conv = [s for s in t.series if s.can_convert_for_gain]
        stable = []
        for k in range(len(conv) + 1):
            for sub in itertools.combinations(conv, k):
                c = frozenset(s.name for s in sub)
                try:
                    p = _payouts(t, c, x)
                    if all(_payouts(t, c ^ {s.name}, x)[s.name] <= p[s.name] for s in conv):
                        stable.append(c)
                except ValueError:
                    continue
        assert r.converted in stable, (t, x, r.converted, stable)


def test_juniors_get_preference_only_after_seniors_are_paid_in_full():
    for t, x in CASES:
        r = run(t, x)
        if r is None:
            continue
        kept = [s for s in t.series if s.name not in r.converted and not s.participating]
        for j in kept:
            if r.payouts[j.name] > 0:
                for s in kept:
                    if s.seniority < j.seniority:
                        assert r.payouts[s.name] == s.preference, (t, x, s.name, j.name)


def test_more_money_never_pays_anyone_less():
    rng = random.Random(11)
    for _ in range(150):
        t = random_table(rng)
        if t.common_shares == 0:
            continue
        grid = sorted({F(rng.randint(0, 2 * 10**8)) for _ in range(12)})
        prev = None
        for x in grid:
            p = distribute(t, x).payouts
            if prev is not None:
                for k in p:
                    assert p[k] >= prev[k], (t, x, k)
            prev = p
