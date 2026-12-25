#!/usr/bin/env python3
"""Conservative character-budget helper for APEX instruction packages.

Uses only the Python standard library (Python 3.10+). Because host platforms
such as ChatGPT Custom Instructions do not document whether character caps are
enforced via Unicode code points or UTF-16 code units, this helper measures and
enforces both metrics conservatively.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

COMPACT_CHAR_LIMIT = 1500
EXTENDED_CHAR_LIMIT = 5000

PACKAGE_LIMITS: dict[str, int] = {
    "compact": COMPACT_CHAR_LIMIT,
    "extended": EXTENDED_CHAR_LIMIT,
}


@dataclass(frozen=True)
class BudgetResult:
    """Immutable result of validating an instruction string against a limit."""

    code_points: int
    utf16_code_units: int
    limit: int
    is_empty: bool
    within_limit: bool
    reasons: tuple[str, ...] = ()

    @property
    def effective_count(self) -> int:
        """Return the stricter (larger) of code-point and UTF-16 counts."""
        return max(self.code_points, self.utf16_code_units)

    @property
    def remaining(self) -> int:
        """Return remaining budget under the stricter metric (negative if over)."""
        return self.limit - self.effective_count


def count_code_points(text: str) -> int:
    """Return the number of Unicode code points in ``text``."""
    if not isinstance(text, str):
        raise TypeError(f"Expected str, got {type(text).__name__}")
    return len(text)


def count_utf16_code_units(text: str) -> int:
    """Return the number of UTF-16 code units in ``text``.

    BMP characters count as 1 unit; supplementary-plane characters (such as
    many emoji) encode as surrogate pairs and count as 2 units. Lone surrogates
    raise ``UnicodeEncodeError``.
    """
    if not isinstance(text, str):
        raise TypeError(f"Expected str, got {type(text).__name__}")
    return len(text.encode("utf-16-le")) // 2


def validate_budget(text: str, limit: int, *, allow_empty: bool = False) -> BudgetResult:
    """Validate ``text`` conservatively using both code points and UTF-16 units."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ValueError(f"Limit must be a positive integer, got {limit!r}")

    code_points = count_code_points(text)
    utf16_units = count_utf16_code_units(text)
    is_empty = len(text.strip()) == 0

    reasons: list[str] = []
    if is_empty and not allow_empty:
        reasons.append("Instruction text is empty or whitespace-only.")
    if code_points > limit:
        reasons.append(f"Unicode code points ({code_points}) exceed limit ({limit}).")
    if utf16_units > limit:
        reasons.append(f"UTF-16 code units ({utf16_units}) exceed limit ({limit}).")

    return BudgetResult(
        code_points=code_points,
        utf16_code_units=utf16_units,
        limit=limit,
        is_empty=is_empty,
        within_limit=len(reasons) == 0,
        reasons=tuple(reasons),
    )


def validate_package_budget(
    text: str,
    package: str,
    *,
    allow_empty: bool = False,
) -> BudgetResult:
    """Validate ``text`` against a named APEX package limit."""
    if package not in PACKAGE_LIMITS:
        valid = ", ".join(sorted(PACKAGE_LIMITS))
        raise ValueError(f"Unknown package {package!r}. Expected one of: {valid}")
    return validate_budget(text, PACKAGE_LIMITS[package], allow_empty=allow_empty)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check an instruction text file against APEX character budgets."
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument(
        "--package",
        choices=sorted(PACKAGE_LIMITS),
        help="Named package limit to enforce.",
    )
    target.add_argument(
        "--limit",
        type=int,
        help="Explicit positive character limit to enforce.",
    )
    parser.add_argument("path", type=Path, help="UTF-8 instruction file to inspect.")
    args = parser.parse_args(argv)

    if not args.path.is_file():
        print(f"ERROR: File not found: {args.path}", file=sys.stderr)
        return 2

    try:
        text = args.path.read_text(encoding="utf-8")
        if args.package is not None:
            result = validate_package_budget(text, args.package)
        else:
            result = validate_budget(text, args.limit)
    except (UnicodeDecodeError, UnicodeEncodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    status = "PASS" if result.within_limit else "FAIL"
    print(f"{status}: {args.path}")
    print(f"  Unicode code points: {result.code_points}")
    print(f"  UTF-16 code units:   {result.utf16_code_units}")
    print(f"  Limit:               {result.limit}")
    print(f"  Remaining (strict):  {result.remaining}")
    for reason in result.reasons:
        print(f"  Reason:              {reason}")
    return 0 if result.within_limit else 1


if __name__ == "__main__":
    sys.exit(main())
