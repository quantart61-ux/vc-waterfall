from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction


def money(x: object) -> Fraction:
    """Parse a non-negative finite amount exactly ("1.5", 2, Fraction). Floats are refused: they
    are not exact, and NaN/Inf must never become a number."""
    if isinstance(x, bool) or isinstance(x, float):
        raise ValueError(f"amount must be a string, int or Fraction, not {type(x).__name__}: {x!r}")
    try:
        v = Fraction(x)  # type: ignore[arg-type]
    except (ValueError, TypeError, ZeroDivisionError) as e:
        raise ValueError(f"not an exact amount: {x!r}") from e
    if v < 0:
        raise ValueError(f"amount must be >= 0: {x!r}")
    return v


@dataclass(frozen=True)
class Series:
    """A preferred share series.

    invested:      money paid in; the liquidation preference is invested * multiple.
    seniority:     1 is paid first; equal numbers are paid pari passu (pro rata to preference).
    participating: after its preference, also shares the rest with common, as converted.
    cap:           for participating series, a cap on (preference + participation) as a multiple
                   of `invested`; the series converts to common when that pays more.
    """

    name: str
    shares: Fraction
    invested: Fraction
    multiple: Fraction = Fraction(1)
    seniority: int = 1
    participating: bool = False
    cap: Fraction | None = None

    def __post_init__(self) -> None:
        if not self.name or self.name == "Common":
            raise ValueError("series name must be non-empty and not 'Common'")
        if self.shares <= 0:
            raise ValueError(f"{self.name}: shares must be > 0")
        if self.multiple < 0:
            raise ValueError(f"{self.name}: multiple must be >= 0")
        if self.seniority < 1:
            raise ValueError(f"{self.name}: seniority must be >= 1")
        if self.cap is not None and (not self.participating or self.cap < self.multiple):
            raise ValueError(f"{self.name}: cap needs participating=True and cap >= multiple")

    @property
    def preference(self) -> Fraction:
        return self.invested * self.multiple

    @property
    def can_convert_for_gain(self) -> bool:
        """Uncapped participating series never gain by converting (they get the same share plus the preference)."""
        return not self.participating or self.cap is not None


@dataclass(frozen=True)
class CapTable:
    common_shares: Fraction
    series: tuple[Series, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.common_shares < 0:
            raise ValueError("common_shares must be >= 0")
        names = [s.name for s in self.series]
        if len(set(names)) != len(names):
            raise ValueError("series names must be unique")
        if self.common_shares + sum((s.shares for s in self.series), Fraction(0)) <= 0:
            raise ValueError("the cap table has no shares")

    @staticmethod
    def from_dict(d: dict) -> "CapTable":
        allowed = {"name", "shares", "invested", "multiple", "seniority", "participating", "cap"}
        out = []
        for s in d.get("series", []):
            extra = set(s) - allowed
            if extra:
                raise ValueError(f"unknown series field(s): {sorted(extra)}")
            out.append(Series(
                name=str(s["name"]), shares=money(s["shares"]), invested=money(s["invested"]),
                multiple=money(s.get("multiple", 1)), seniority=int(s.get("seniority", 1)),
                participating=bool(s.get("participating", False)),
                cap=None if s.get("cap") is None else money(s["cap"]),
            ))
        return CapTable(common_shares=money(d.get("common_shares", 0)), series=tuple(out))
