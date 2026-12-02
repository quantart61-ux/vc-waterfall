"""Hand-computed examples. Amounts in dollars; 'A', 'B' are preferred series."""
from fractions import Fraction as F

import pytest

from vc_waterfall import CapTable, Series, distribute


def table(*series, common=1_000_000):
    return CapTable(common_shares=F(common), series=tuple(series))


def A(**kw):
    base = dict(name="A", shares=F(250_000), invested=F(1_000_000))
    return Series(**{**base, **kw})


def pay(t, exit_):
    r = distribute(t, exit_)
    return {k: v for k, v in r.payouts.items()}, r.converted


def test_non_participating_takes_preference_when_it_is_worth_more():
    p, conv = pay(table(A()), 2_000_000)          # convert would give 20% x 2M = 400k < 1M
    assert p == {"Common": 1_000_000, "A": 1_000_000} and conv == frozenset()


def test_non_participating_converts_when_common_is_worth_more():
    p, conv = pay(table(A()), 10_000_000)         # 20% x 10M = 2M > 1M
    assert p == {"Common": 8_000_000, "A": 2_000_000} and conv == {"A"}


def test_indifference_point_keeps_the_preference():
    p, conv = pay(table(A()), 5_000_000)          # 20% x 5M = 1M = preference: no strict gain
    assert p == {"Common": 4_000_000, "A": 1_000_000} and conv == frozenset()


def test_participating_gets_preference_plus_its_share():
    p, _ = pay(table(A(participating=True)), 3_000_000)   # 1M + 20% x 2M
    assert p == {"Common": 1_600_000, "A": 1_400_000}


def test_capped_participating_stops_at_the_cap_then_converts():
    t = table(A(participating=True, cap=F(2)))
    assert pay(t, 6_000_000)[0] == {"Common": 4_000_000, "A": 2_000_000}   # 1M + 20% x 5M = 2M = cap
    p, conv = pay(t, 20_000_000)                                          # capped 2M < convert 4M
    assert p == {"Common": 16_000_000, "A": 4_000_000} and conv == {"A"}


def test_seniority_pays_senior_first():
    b = Series(name="B", shares=F(200_000), invested=F(2_000_000), seniority=1)
    a = A(seniority=2)
    p, _ = pay(table(a, b), 2_500_000)
    assert p == {"Common": 0, "A": 500_000, "B": 2_000_000}


def test_pari_passu_is_pro_rata_to_preference():
    b = Series(name="B", shares=F(200_000), invested=F(2_000_000))
    p, _ = pay(table(A(), b), 1_500_000)
    assert p == {"Common": 0, "A": 500_000, "B": 1_000_000}


def test_multiple_scales_the_preference():
    p, _ = pay(table(A(multiple=F(2))), 3_000_000)          # 2x of 1M = 2M first
    assert p == {"Common": 1_000_000, "A": 2_000_000}


def test_cents_add_up_exactly():
    t = CapTable(common_shares=F(1), series=(Series(name="X", shares=F(1), invested=F(0)),
                                             Series(name="Y", shares=F(1), invested=F(0))))
    c = distribute(t, "1").cents()
    assert sum(c.values()) == 100 and sorted(c.values()) == [33, 33, 34]


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1.5, "-1", "abc", True])
def test_inexact_or_invalid_amounts_are_refused(bad):
    with pytest.raises(ValueError):
        distribute(table(A()), bad)


def test_invalid_cap_tables_are_refused():
    with pytest.raises(ValueError):
        Series(name="A", shares=F(0), invested=F(1))
    with pytest.raises(ValueError):
        Series(name="A", shares=F(1), invested=F(1), cap=F(2))            # cap without participation
    with pytest.raises(ValueError):
        CapTable.from_dict({"common_shares": 1, "series": [{"name": "A", "shares": 1, "invested": 1, "typo": 1}]})
