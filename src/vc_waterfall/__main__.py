"""python -m vc_waterfall CAP_TABLE.json EXIT_AMOUNT [EXIT_AMOUNT ...]"""
import json
import sys

from . import CapTable, distribute


def _fmt(cents: int) -> str:
    """Whole cents as 1,234.56, exact for any size (no float)."""
    return f"{cents // 100:,}.{cents % 100:02d}".rjust(16)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        table = CapTable.from_dict(json.load(f))
    names = ["Common"] + [s.name for s in table.series]
    print("exit".rjust(16) + "".join(n.rjust(16) for n in names) + "  converted")
    for amount in argv[1:]:
        r = distribute(table, amount)
        c = r.cents()
        total = round(r.proceeds * 100)
        print(_fmt(total) + "".join(_fmt(c[n]) for n in names) + "  " + (",".join(sorted(r.converted)) or "-"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
