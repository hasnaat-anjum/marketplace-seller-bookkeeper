"""Integer-cent money helpers. No float drift, ever."""
from __future__ import annotations
import re
from decimal import Decimal, ROUND_HALF_UP

def parse_money(value) -> int:
    """Parse '$1,234.56', '(12.00)', '-3.5', 12, Decimal -> cents (int)."""
    if isinstance(value, int):
        return value * 100
    if isinstance(value, Decimal):
        return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if isinstance(value, float):
        return parse_money(Decimal(str(value)))
    s = str(value).strip()
    if not s:
        raise ValueError("empty money value")
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = re.sub(r"[$£€,\s]", "", s)
    if s.startswith("+"):
        s = s[1:]
    if s.startswith("-"):
        neg, s = True, s[1:]
    if not re.fullmatch(r"\d+(\.\d{1,4})?", s):
        raise ValueError(f"invalid money value: {value!r}")
    cents = int((Decimal(s) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return -cents if neg else cents

def fmt(cents: int, symbol: str = "$") -> str:
    sign = "-" if cents < 0 else ""
    a = abs(int(cents))
    return f"{sign}{symbol}{a // 100:,}.{a % 100:02d}"

def pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 2) if whole else 0.0
