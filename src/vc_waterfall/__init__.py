"""VC exit waterfall: who gets what when a startup is sold. Exact arithmetic (fractions)."""
from .model import CapTable, Series
from .waterfall import Result, distribute

__all__ = ["CapTable", "Series", "Result", "distribute"]
