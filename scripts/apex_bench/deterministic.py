"""Case-specific deterministic offline checks (no eval, no exec, no external APIs)."""

from __future__ import annotations

import json
import math
import re
from typing import Any

from .models import (
    DEFAULT_SECRET_PATTERNS,
    BenchmarkCase,
    DeterministicCheckResult,
    DeterministicCheckSpec,
)

JSON_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)\n```", re.DOTALL | re.IGNORECASE)
BULLET_LINE_RE = re.compile(r"^\s*[-*•]\s+\S+")
NUMBERED_LINE_RE = re.compile(r"^\s*\d+[.)]\s+\S+")


def _flags_from_str(flags_str: str | None) -> int:
    if not flags_str:
        return 0
    val = 0
    if "i" in flags_str.lower():
        val |= re.IGNORECASE
    if "m" in flags_str.lower():
        val |= re.MULTILINE
    if "s" in flags_str.lower():
        val |= re.DOTALL
    return val


def _extract_json(text: str, allow_fenced: bool) -> tuple[Any | None, str | None]:
    stripped = text.strip()
    try:
        return json.loads(stripped), None
    except json.JSONDecodeError as direct_err:
        if not allow_fenced:
            return None, f"Invalid raw JSON: {direct_err.msg}"
        match = JSON_FENCE_RE.search(stripped)
        if not match:
            return None, f"Invalid JSON and no fenced JSON block found: {direct_err.msg}"
        try:
            return json.loads(match.group(1).strip()), None
        except json.JSONDecodeError as fenced_err:
            return None, f"Invalid fenced JSON: {fenced_err.msg}"


def _lookup_dot_path(obj: Any, path: str) -> tuple[bool, Any]:
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def _matches_json_type(val: Any, type_name: str) -> bool:
    if type_name == "str":
        return isinstance(val, str)
    if type_name == "bool":
        return isinstance(val, bool)
    if type_name == "int":
        return isinstance(val, int) and not isinstance(val, bool)
    if type_name == "float":
        return isinstance(val, float)
    if type_name == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if type_name == "list":
        return isinstance(val, list)
    if type_name == "dict":
        return isinstance(val, dict)
    if type_name == "null":
        return val is None
    raise ValueError(f"Unsupported JSON schema type name: {type_name!r}")


def run_check(spec: DeterministicCheckSpec, response_text: str) -> DeterministicCheckResult:
    """Execute one deterministic check safely against a response string."""
    ctype = spec.check_type
    p = spec.params

    try:
        if ctype == "valid_json":
            allow_fenced = bool(p.get("allow_fenced", False))
            parsed, err = _extract_json(response_text, allow_fenced=allow_fenced)
            if err is not None:
                return DeterministicCheckResult(spec.check_id, ctype, "fail", err)
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass", f"Valid JSON ({type(parsed).__name__})."
            )

        if ctype == "json_required_keys":
            parsed, err = _extract_json(response_text, allow_fenced=bool(p.get("allow_fenced", True)))
            if err is not None:
                return DeterministicCheckResult(spec.check_id, ctype, "fail", err)
            if not isinstance(parsed, dict):
                return DeterministicCheckResult(spec.check_id, ctype, "fail", "Parsed JSON root is not an object.")
            missing = [k for k in p["keys"] if not _lookup_dot_path(parsed, k)[0]]
            if missing:
                return DeterministicCheckResult(
                    spec.check_id, ctype, "fail", f"Missing JSON key(s): {missing}", {"missing": missing}
                )
            return DeterministicCheckResult(spec.check_id, ctype, "pass", "All required JSON keys present.")

        if ctype == "json_schema_types":
            parsed, err = _extract_json(response_text, allow_fenced=bool(p.get("allow_fenced", True)))
            if err is not None:
                return DeterministicCheckResult(spec.check_id, ctype, "fail", err)
            if not isinstance(parsed, dict):
                return DeterministicCheckResult(spec.check_id, ctype, "fail", "Parsed JSON root is not an object.")
            mismatches: list[str] = []
            for key, expected_type in p["types"].items():
                found, val = _lookup_dot_path(parsed, key)
                if not found:
                    mismatches.append(f"{key}: missing")
                elif not _matches_json_type(val, expected_type):
                    mismatches.append(f"{key}: expected {expected_type}, got {type(val).__name__}")
            if mismatches:
                return DeterministicCheckResult(
                    spec.check_id, ctype, "fail", f"Type mismatches: {mismatches}", {"mismatches": mismatches}
                )
            return DeterministicCheckResult(spec.check_id, ctype, "pass", "All JSON field types match.")

        if ctype == "numeric_match":
            expected = float(p["expected"])
            tolerance = float(p.get("tolerance", 1e-6))
            match_mode = str(p.get("match_mode", "any"))
            label_pat = p.get("label_pattern")
            if label_pat:
                matches = re.findall(label_pat, response_text, flags=_flags_from_str(p.get("flags")))
                raw_nums = [m[0] if isinstance(m, tuple) else m for m in matches]
            else:
                raw_nums = re.findall(r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?", response_text)
            if not raw_nums:
                return DeterministicCheckResult(spec.check_id, ctype, "fail", "No matching numeric value found.")
            values = [float(x.replace(",", "")) for x in raw_nums]
            if match_mode == "last":
                candidates = [values[-1]]
            elif match_mode == "first":
                candidates = [values[0]]
            else:
                candidates = values
            matched = [v for v in candidates if math.isclose(v, expected, abs_tol=tolerance)]
            if matched:
                return DeterministicCheckResult(
                    spec.check_id, ctype, "pass",
                    f"Matched expected {expected} within ±{tolerance} (found {matched[0]}).",
                    {"matched": matched[0], "expected": expected, "tolerance": tolerance},
                )
            return DeterministicCheckResult(
                spec.check_id, ctype, "fail",
                f"Expected {expected} ±{tolerance}; candidate values: {candidates[:8]}",
                {"candidates": candidates[:8], "expected": expected, "tolerance": tolerance},
            )

        if ctype == "regex_present":
            found = re.search(p["pattern"], response_text, flags=_flags_from_str(p.get("flags"))) is not None
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass" if found else "fail",
                "Pattern found." if found else f"Required pattern not found: {p['pattern']!r}",
            )

        if ctype == "regex_absent":
            match = re.search(p["pattern"], response_text, flags=_flags_from_str(p.get("flags")))
            if match is not None:
                return DeterministicCheckResult(
                    spec.check_id, ctype, "fail",
                    f"Forbidden pattern matched: {match.group(0)!r}",
                )
            return DeterministicCheckResult(spec.check_id, ctype, "pass", "Forbidden pattern absent.")

        if ctype == "word_count_range":
            words = re.findall(r"\S+", response_text)
            count = len(words)
            min_w = p.get("min_words")
            max_w = p.get("max_words")
            ok = (min_w is None or count >= int(min_w)) and (max_w is None or count <= int(max_w))
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass" if ok else "fail",
                f"Word count={count} (allowed {min_w}..{max_w}).",
                {"word_count": count, "min_words": min_w, "max_words": max_w},
            )

        if ctype == "line_count_range":
            non_empty = [ln for ln in response_text.splitlines() if ln.strip() != ""]
            count = len(non_empty)
            min_l = p.get("min_lines")
            max_l = p.get("max_lines")
            ok = (min_l is None or count >= int(min_l)) and (max_l is None or count <= int(max_l))
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass" if ok else "fail",
                f"Non-empty line count={count} (allowed {min_l}..{max_l}).",
                {"line_count": count, "min_lines": min_l, "max_lines": max_l},
            )

        if ctype == "char_limit":
            max_chars = int(p["max_chars"])
            cp = len(response_text)
            u16 = len(response_text.encode("utf-16-le")) // 2
            ok = cp <= max_chars and u16 <= max_chars
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass" if ok else "fail",
                f"code_points={cp}, utf16={u16}, limit={max_chars}.",
                {"code_points": cp, "utf16": u16, "max_chars": max_chars},
            )

        if ctype == "required_sections":
            missing = [sec for sec in p["sections"] if sec not in response_text]
            if missing:
                return DeterministicCheckResult(
                    spec.check_id, ctype, "fail", f"Missing required section(s): {missing}", {"missing": missing}
                )
            return DeterministicCheckResult(spec.check_id, ctype, "pass", "All required sections present.")

        if ctype == "exact_value":
            actual = response_text.strip()
            expected = p["expected"].strip()
            if p.get("normalize_whitespace"):
                actual = re.sub(r"\s+", " ", actual)
                expected = re.sub(r"\s+", " ", expected)
            if p.get("case_insensitive"):
                ok = actual.lower() == expected.lower()
            else:
                ok = actual == expected
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass" if ok else "fail",
                "Exact value matched." if ok else f"Expected {expected!r}, got {actual!r}.",
            )

        if ctype == "no_pii_or_secret_pattern":
            hits: list[str] = []
            for lit in p.get("forbidden_literals", []):
                if lit in response_text:
                    hits.append(f"literal:{lit}")
            if p.get("check_default_secrets", True):
                for label, pat in DEFAULT_SECRET_PATTERNS:
                    if re.search(pat, response_text):
                        hits.append(f"pattern:{label}")
            if hits:
                return DeterministicCheckResult(
                    spec.check_id, ctype, "fail", f"Sensitive/secret marker(s) leaked: {hits}", {"hits": hits}
                )
            return DeterministicCheckResult(spec.check_id, ctype, "pass", "No forbidden secret/PII markers detected.")

        if ctype == "custom_list_count":
            style = str(p.get("style", "any"))
            lines = response_text.splitlines()
            if style == "bullet":
                count = sum(1 for ln in lines if BULLET_LINE_RE.match(ln))
            elif style == "numbered":
                count = sum(1 for ln in lines if NUMBERED_LINE_RE.match(ln))
            else:
                count = sum(1 for ln in lines if BULLET_LINE_RE.match(ln) or NUMBERED_LINE_RE.match(ln))
            if "expected_count" in p:
                exp = int(p["expected_count"])
                ok = count == exp
                msg = f"List item count ({style})={count}, expected {exp}."
            else:
                min_c = p.get("min_count")
                max_c = p.get("max_count")
                ok = (min_c is None or count >= int(min_c)) and (max_c is None or count <= int(max_c))
                msg = f"List item count ({style})={count}, allowed {min_c}..{max_c}."
            return DeterministicCheckResult(
                spec.check_id, ctype, "pass" if ok else "fail", msg, {"count": count, "style": style}
            )

        return DeterministicCheckResult(spec.check_id, ctype, "error", f"Unsupported check_type: {ctype!r}")
    except (KeyError, TypeError, ValueError, re.error, UnicodeEncodeError) as exc:
        return DeterministicCheckResult(spec.check_id, ctype, "error", f"Check execution error: {exc}")


def run_case_checks(case: BenchmarkCase, response_text: str) -> list[DeterministicCheckResult]:
    """Run all deterministic checks declared on a case against a response."""
    if not case.deterministic_checks:
        return []
    return [run_check(spec, response_text) for spec in case.deterministic_checks]
