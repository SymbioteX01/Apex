"""Unit tests for conservative instruction character-budget validation."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.instruction_budget import (  # noqa: E402
    COMPACT_CHAR_LIMIT,
    EXTENDED_CHAR_LIMIT,
    count_code_points,
    count_utf16_code_units,
    main,
    validate_budget,
    validate_package_budget,
)


class TestCharacterCounting(unittest.TestCase):
    def test_empty_string_counts_zero(self) -> None:
        self.assertEqual(count_code_points(""), 0)
        self.assertEqual(count_utf16_code_units(""), 0)

    def test_ascii_counts_match(self) -> None:
        sample = "Hello, APEX!\nLine 2."
        self.assertEqual(count_code_points(sample), 20)
        self.assertEqual(count_utf16_code_units(sample), 20)

    def test_bmp_non_ascii_counts_as_one_each(self) -> None:
        # Latin accented, CJK, Greek, and em dash are all in the BMP (U+0000..U+FFFF).
        sample = "é中Ω—"
        self.assertEqual(count_code_points(sample), 4)
        self.assertEqual(count_utf16_code_units(sample), 4)

    def test_combining_mark_counts_two_code_points_and_units(self) -> None:
        decomposed = "e\u0301"
        composed = "\u00e9"
        self.assertEqual(count_code_points(decomposed), 2)
        self.assertEqual(count_utf16_code_units(decomposed), 2)
        self.assertEqual(count_code_points(composed), 1)
        self.assertEqual(count_utf16_code_units(composed), 1)

    def test_supplementary_plane_emoji_surrogate_pair(self) -> None:
        emoji = "😀"  # U+1F600
        self.assertEqual(count_code_points(emoji), 1)
        self.assertEqual(count_utf16_code_units(emoji), 2)

    def test_regional_indicator_flag_emoji(self) -> None:
        flag = "🇮🇳"  # two supplementary-plane regional indicators
        self.assertEqual(count_code_points(flag), 2)
        self.assertEqual(count_utf16_code_units(flag), 4)

    def test_zwj_emoji_sequence(self) -> None:
        family = "👨\u200d👩\u200d👧\u200d👦"  # 4 astral emojis + 3 BMP ZWJ chars
        self.assertEqual(count_code_points(family), 7)
        self.assertEqual(count_utf16_code_units(family), 11)

    def test_line_endings_lf_vs_crlf(self) -> None:
        lf = "a\nb\nc"
        crlf = "a\r\nb\r\nc"
        self.assertEqual(count_code_points(lf), 5)
        self.assertEqual(count_utf16_code_units(lf), 5)
        self.assertEqual(count_code_points(crlf), 7)
        self.assertEqual(count_utf16_code_units(crlf), 7)

    def test_lone_surrogate_rejected(self) -> None:
        with self.assertRaises(UnicodeEncodeError):
            count_utf16_code_units("\ud800")

    def test_non_string_rejected(self) -> None:
        with self.assertRaises(TypeError):
            count_code_points(b"abc")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            count_utf16_code_units(123)  # type: ignore[arg-type]


class TestBudgetValidation(unittest.TestCase):
    def test_package_constants(self) -> None:
        self.assertEqual(COMPACT_CHAR_LIMIT, 1500)
        self.assertEqual(EXTENDED_CHAR_LIMIT, 5000)

    def test_empty_and_whitespace_rejected_by_default(self) -> None:
        for sample in ("", "   ", "\n\t\r\n"):
            with self.subTest(sample=sample):
                result = validate_package_budget(sample, "compact")
                self.assertFalse(result.within_limit)
                self.assertTrue(result.is_empty)
                self.assertEqual(result.reasons, ("Instruction text is empty or whitespace-only.",))

    def test_empty_allowed_when_opted_in(self) -> None:
        result = validate_package_budget("", "compact", allow_empty=True)
        self.assertTrue(result.within_limit)
        self.assertTrue(result.is_empty)
        self.assertEqual(result.remaining, COMPACT_CHAR_LIMIT)

    def test_compact_boundary_conditions(self) -> None:
        below = validate_package_budget("a" * 1499, "compact")
        self.assertTrue(below.within_limit)
        self.assertEqual(below.remaining, 1)

        exact = validate_package_budget("a" * 1500, "compact")
        self.assertTrue(exact.within_limit)
        self.assertEqual(exact.remaining, 0)

        over = validate_package_budget("a" * 1501, "compact")
        self.assertFalse(over.within_limit)
        self.assertEqual(over.remaining, -1)
        self.assertEqual(len(over.reasons), 2)

    def test_extended_boundary_conditions(self) -> None:
        below = validate_package_budget("x" * 4999, "extended")
        self.assertTrue(below.within_limit)
        self.assertEqual(below.remaining, 1)

        exact = validate_package_budget("x" * 5000, "extended")
        self.assertTrue(exact.within_limit)
        self.assertEqual(exact.remaining, 0)

        over = validate_package_budget("x" * 5001, "extended")
        self.assertFalse(over.within_limit)
        self.assertEqual(over.remaining, -1)
        self.assertEqual(len(over.reasons), 2)

    def test_emoji_causes_utf16_rejection_while_code_points_fit_compact(self) -> None:
        # 1499 ASCII + 1 astral emoji = 1500 code points, 1501 UTF-16 code units.
        text = ("a" * 1499) + "😀"
        result = validate_package_budget(text, "compact")
        self.assertEqual(result.code_points, 1500)
        self.assertEqual(result.utf16_code_units, 1501)
        self.assertEqual(result.effective_count, 1501)
        self.assertEqual(result.remaining, -1)
        self.assertFalse(result.within_limit)
        self.assertEqual(len(result.reasons), 1)
        self.assertIn("UTF-16 code units", result.reasons[0])

    def test_emoji_causes_utf16_rejection_while_code_points_fit_extended(self) -> None:
        # 2501 astral emojis = 2501 code points, 5002 UTF-16 code units.
        text = "😀" * 2501
        result = validate_package_budget(text, "extended")
        self.assertEqual(result.code_points, 2501)
        self.assertEqual(result.utf16_code_units, 5002)
        self.assertFalse(result.within_limit)
        self.assertEqual(result.remaining, -2)
        self.assertIn("UTF-16 code units", result.reasons[0])

    def test_excessive_length_rejected_for_both_targets(self) -> None:
        text = "z" * 10000
        compact_res = validate_package_budget(text, "compact")
        extended_res = validate_package_budget(text, "extended")
        self.assertFalse(compact_res.within_limit)
        self.assertEqual(compact_res.remaining, -8500)
        self.assertFalse(extended_res.within_limit)
        self.assertEqual(extended_res.remaining, -5000)

    def test_invalid_limits_and_unknown_package(self) -> None:
        for bad_limit in (0, -1, True, False, 1.5):
            with self.subTest(bad_limit=bad_limit):
                with self.assertRaises(ValueError):
                    validate_budget("ok", bad_limit)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            validate_package_budget("ok", "nonexistent")


class TestBudgetCLI(unittest.TestCase):
    def test_cli_pass_fail_and_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ok_file = tmp_path / "ok.txt"
            ok_file.write_text("a" * 1500, encoding="utf-8")
            over_file = tmp_path / "over.txt"
            over_file.write_text("a" * 1501, encoding="utf-8")
            missing = tmp_path / "missing.txt"

            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--package", "compact", str(ok_file)])
            self.assertEqual(code, 0)
            self.assertIn("PASS:", out.getvalue())

            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--package", "compact", str(over_file)])
            self.assertEqual(code, 1)
            self.assertIn("FAIL:", out.getvalue())

            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["--limit", "10", str(missing)])
            self.assertEqual(code, 2)
            self.assertIn("File not found", err.getvalue())


if __name__ == "__main__":
    unittest.main()
