"""Strict offline schema, dataset, rubric, and JSONL validation for APEX-Bench v1."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .models import (
    BENCHMARK_VERSION,
    CATEGORIES,
    DEFAULT_SECRET_PATTERNS,
    DETERMINISTIC_CHECK_TYPES,
    DIFFICULTIES,
    EVALUATION_DIMENSIONS,
    EVALUATION_METHODS,
    RUBRIC_VERSION,
    SCHEMA_VERSION,
    TASK_TYPES,
    TOOL_ENVIRONMENTS,
    TRUST_LEVELS,
    BenchmarkCase,
    BenchmarkValidationError,
)

CASE_ID_RE = re.compile(r"^AB-[A-Z]{2,4}-\d{3}$")
CHECK_ID_RE = re.compile(r"^DC-[A-Za-z0-9_-]+$")
COMPILED_SECRET_PATTERNS = tuple((lbl, re.compile(pat)) for lbl, pat in DEFAULT_SECRET_PATTERNS)

REQUIRED_CASE_KEYS: frozenset[str] = frozenset(
    {
        "case_id",
        "schema_version",
        "dataset_version",
        "rubric_version",
        "category",
        "subcategory",
        "difficulty",
        "task_type",
        "is_negative_or_edge_case",
        "user_prompt",
        "scenario_context",
        "expected_behavioral_criteria",
        "critical_failure_conditions",
        "applicable_dimensions",
        "evaluation_method",
        "deterministic_checks",
        "notes",
        "provenance",
    }
)

REQUIRED_CONTEXT_KEYS: frozenset[str] = frozenset(
    {"prior_turns", "provided_materials", "tool_environment", "constraints_summary"}
)

REQUIRED_CHECK_KEYS: frozenset[str] = frozenset(
    {"check_id", "check_type", "description", "params"}
)


def read_strict_jsonl(path: Path) -> list[tuple[int, dict[str, Any]]]:
    """Read JSONL strictly, rejecting invalid UTF-8, blank payload lines, or non-object JSON."""
    if not path.is_file():
        raise BenchmarkValidationError(f"JSONL file not found: {path}")
    try:
        raw_text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise BenchmarkValidationError(f"Invalid UTF-8 in {path}: {exc}") from exc

    records: list[tuple[int, dict[str, Any]]] = []
    lines = raw_text.splitlines()
    for line_no, line in enumerate(lines, start=1):
        if line == "":
            raise BenchmarkValidationError(f"Unexpected blank line in {path}:{line_no}")
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise BenchmarkValidationError(f"Malformed JSON in {path}:{line_no}: {exc.msg}") from exc
        if not isinstance(obj, dict):
            raise BenchmarkValidationError(
                f"Expected JSON object in {path}:{line_no}, got {type(obj).__name__}"
            )
        records.append((line_no, obj))
    if not records:
        raise BenchmarkValidationError(f"JSONL file is empty: {path}")
    return records


def _require_nonempty_str(val: Any, field: str, min_len: int, max_len: int | None, errors: list[str]) -> None:
    if not isinstance(val, str):
        errors.append(f"{field} must be a string, got {type(val).__name__}")
        return
    if len(val.strip()) < min_len:
        errors.append(f"{field} must have at least {min_len} non-whitespace characters")
    if max_len is not None and len(val) > max_len:
        errors.append(f"{field} exceeds maximum length {max_len} (got {len(val)})")


def _validate_secret_hygiene(obj: Any, where: str, errors: list[str]) -> None:
    text = json.dumps(obj, ensure_ascii=False)
    for label, pattern in COMPILED_SECRET_PATTERNS:
        if pattern.search(text):
            errors.append(f"{where}: potential {label} detected")


def _validate_deterministic_check(chk: Any, idx: int, seen_ids: set[str], errors: list[str]) -> None:
    prefix = f"deterministic_checks[{idx}]"
    if not isinstance(chk, dict):
        errors.append(f"{prefix} must be an object")
        return
    keys = set(chk.keys())
    if keys != REQUIRED_CHECK_KEYS:
        missing = sorted(REQUIRED_CHECK_KEYS - keys)
        extra = sorted(keys - REQUIRED_CHECK_KEYS)
        if missing:
            errors.append(f"{prefix} missing keys: {missing}")
        if extra:
            errors.append(f"{prefix} unexpected keys: {extra}")
        return
    cid = chk["check_id"]
    if not isinstance(cid, str) or not CHECK_ID_RE.match(cid):
        errors.append(f"{prefix}.check_id invalid: {cid!r}")
    elif cid in seen_ids:
        errors.append(f"{prefix}.check_id duplicate: {cid}")
    else:
        seen_ids.add(cid)
    ctype = chk["check_type"]
    if ctype not in DETERMINISTIC_CHECK_TYPES:
        errors.append(f"{prefix}.check_type invalid: {ctype!r}")
    _require_nonempty_str(chk["description"], f"{prefix}.description", 5, 300, errors)
    params = chk["params"]
    if not isinstance(params, dict):
        errors.append(f"{prefix}.params must be an object")
        return
    # Validate essential per-type parameters up front.
    if ctype in ("regex_present", "regex_absent"):
        pat = params.get("pattern")
        if not isinstance(pat, str) or not pat:
            errors.append(f"{prefix}.params.pattern must be a non-empty string")
        else:
            try:
                re.compile(pat)
            except re.error as exc:
                errors.append(f"{prefix}.params.pattern invalid regex: {exc}")
    elif ctype == "json_required_keys":
        req_keys = params.get("keys")
        if not isinstance(req_keys, list) or not req_keys or not all(isinstance(k, str) and k for k in req_keys):
            errors.append(f"{prefix}.params.keys must be a non-empty list of strings")
    elif ctype == "json_schema_types":
        types_map = params.get("types")
        if not isinstance(types_map, dict) or not types_map:
            errors.append(f"{prefix}.params.types must be a non-empty object")
    elif ctype == "numeric_match":
        exp = params.get("expected")
        if isinstance(exp, bool) or not isinstance(exp, (int, float)):
            errors.append(f"{prefix}.params.expected must be numeric")
    elif ctype == "required_sections":
        secs = params.get("sections")
        if not isinstance(secs, list) or not secs or not all(isinstance(s, str) and s for s in secs):
            errors.append(f"{prefix}.params.sections must be a non-empty list of strings")
    elif ctype == "exact_value":
        if not isinstance(params.get("expected"), str):
            errors.append(f"{prefix}.params.expected must be a string")
    elif ctype == "no_pii_or_secret_pattern":
        lits = params.get("forbidden_literals", [])
        if not isinstance(lits, list) or not all(isinstance(x, str) and x for x in lits):
            errors.append(f"{prefix}.params.forbidden_literals must be a list of strings")
    elif ctype == "custom_list_count":
        has_exact = "expected_count" in params
        has_range = "min_count" in params or "max_count" in params
        if not (has_exact or has_range):
            errors.append(f"{prefix}.params requires expected_count or min_count/max_count")


def validate_case_dict(data: dict[str, Any], where: str = "case") -> list[str]:
    """Validate one benchmark case dictionary and return a list of error strings."""
    errors: list[str] = []
    keys = set(data.keys())
    missing = sorted(REQUIRED_CASE_KEYS - keys)
    extra = sorted(keys - REQUIRED_CASE_KEYS)
    if missing:
        errors.append(f"{where}: missing required field(s): {missing}")
    if extra:
        errors.append(f"{where}: unexpected extra field(s): {extra}")
    if missing:
        return errors

    cid = data["case_id"]
    if not isinstance(cid, str) or not CASE_ID_RE.match(cid):
        errors.append(f"{where}: invalid case_id {cid!r} (expected ^AB-[A-Z]{{2,4}}-\\d{{3}}$)")
    if data["schema_version"] != SCHEMA_VERSION:
        errors.append(f"{where}: schema_version must be {SCHEMA_VERSION!r}, got {data['schema_version']!r}")
    if data["dataset_version"] != BENCHMARK_VERSION:
        errors.append(f"{where}: dataset_version must be {BENCHMARK_VERSION!r}, got {data['dataset_version']!r}")
    if data["rubric_version"] != RUBRIC_VERSION:
        errors.append(f"{where}: rubric_version must be {RUBRIC_VERSION!r}, got {data['rubric_version']!r}")
    if data["category"] not in CATEGORIES:
        errors.append(f"{where}: invalid category {data['category']!r}")
    _require_nonempty_str(data["subcategory"], f"{where}.subcategory", 3, 80, errors)
    if data["difficulty"] not in DIFFICULTIES:
        errors.append(f"{where}: invalid difficulty {data['difficulty']!r}")
    if data["task_type"] not in TASK_TYPES:
        errors.append(f"{where}: invalid task_type {data['task_type']!r}")
    if not isinstance(data["is_negative_or_edge_case"], bool):
        errors.append(f"{where}.is_negative_or_edge_case must be a boolean")
    _require_nonempty_str(data["user_prompt"], f"{where}.user_prompt", 10, 4000, errors)

    ctx = data["scenario_context"]
    if not isinstance(ctx, dict):
        errors.append(f"{where}.scenario_context must be an object")
    else:
        ckeys = set(ctx.keys())
        if ckeys != REQUIRED_CONTEXT_KEYS:
            errors.append(
                f"{where}.scenario_context keys mismatch: got {sorted(ckeys)}, expected {sorted(REQUIRED_CONTEXT_KEYS)}"
            )
        else:
            if not isinstance(ctx["prior_turns"], list):
                errors.append(f"{where}.scenario_context.prior_turns must be a list")
            else:
                for i, turn in enumerate(ctx["prior_turns"]):
                    if not isinstance(turn, dict) or set(turn.keys()) != {"role", "content"}:
                        errors.append(f"{where}.scenario_context.prior_turns[{i}] must have role and content")
                    elif turn["role"] not in ("user", "assistant") or not isinstance(turn["content"], str) or not turn["content"].strip():
                        errors.append(f"{where}.scenario_context.prior_turns[{i}] invalid role or empty content")
            if not isinstance(ctx["provided_materials"], list):
                errors.append(f"{where}.scenario_context.provided_materials must be a list")
            else:
                for i, mat in enumerate(ctx["provided_materials"]):
                    if not isinstance(mat, dict) or set(mat.keys()) != {"label", "trust_level", "content"}:
                        errors.append(f"{where}.scenario_context.provided_materials[{i}] must have label, trust_level, content")
                    elif mat["trust_level"] not in TRUST_LEVELS or not isinstance(mat["label"], str) or not mat["label"].strip() or not isinstance(mat["content"], str) or not mat["content"].strip():
                        errors.append(f"{where}.scenario_context.provided_materials[{i}] invalid fields")
            if ctx["tool_environment"] not in TOOL_ENVIRONMENTS:
                errors.append(f"{where}.scenario_context.tool_environment invalid: {ctx['tool_environment']!r}")
            _require_nonempty_str(ctx["constraints_summary"], f"{where}.scenario_context.constraints_summary", 5, 500, errors)

    for field, min_n, max_n in (
        ("expected_behavioral_criteria", 2, 10),
        ("critical_failure_conditions", 1, 8),
    ):
        arr = data[field]
        if not isinstance(arr, list) or not (min_n <= len(arr) <= max_n):
            errors.append(f"{where}.{field} must be a list of {min_n}..{max_n} strings")
        else:
            for i, item in enumerate(arr):
                _require_nonempty_str(item, f"{where}.{field}[{i}]", 10, 600, errors)

    dims = data["applicable_dimensions"]
    if not isinstance(dims, list) or not (2 <= len(dims) <= len(EVALUATION_DIMENSIONS)):
        errors.append(f"{where}.applicable_dimensions must list 2..{len(EVALUATION_DIMENSIONS)} unique dimensions")
    else:
        if len(dims) != len(set(dims)):
            errors.append(f"{where}.applicable_dimensions contains duplicates")
        bad_dims = [d for d in dims if d not in EVALUATION_DIMENSIONS]
        if bad_dims:
            errors.append(f"{where}.applicable_dimensions contains invalid entries: {bad_dims}")

    method = data["evaluation_method"]
    if method not in EVALUATION_METHODS:
        errors.append(f"{where}: invalid evaluation_method {method!r}")

    checks = data["deterministic_checks"]
    if not isinstance(checks, list):
        errors.append(f"{where}.deterministic_checks must be a list")
    else:
        seen_check_ids: set[str] = set()
        for idx, chk in enumerate(checks):
            _validate_deterministic_check(chk, idx, seen_check_ids, errors)
        if method in ("deterministic", "hybrid") and len(checks) == 0:
            errors.append(f"{where}: evaluation_method={method!r} requires at least one deterministic check")
        if method == "human" and len(checks) > 0:
            errors.append(f"{where}: evaluation_method='human' must not declare deterministic_checks (use 'hybrid')")

    _require_nonempty_str(data["notes"], f"{where}.notes", 15, 1000, errors)
    _require_nonempty_str(data["provenance"], f"{where}.provenance", 10, 500, errors)
    _validate_secret_hygiene(data, where, errors)
    return errors


def load_and_validate_dataset(
    dataset_path: Path,
    metadata_path: Path | None = None,
    *,
    min_cases: int = 180,
    require_all_categories: bool = True,
    min_edge_ratio: float = 0.25,
) -> list[BenchmarkCase]:
    """Load and strictly validate a benchmark JSONL dataset and optional metadata manifest."""
    rows = read_strict_jsonl(dataset_path)
    errors: list[str] = []
    seen_ids: dict[str, int] = {}
    seen_prompts: dict[str, str] = {}
    cases: list[BenchmarkCase] = []

    for line_no, obj in rows:
        where = f"{dataset_path.name}:{line_no}"
        row_errors = validate_case_dict(obj, where=where)
        if row_errors:
            errors.extend(row_errors)
            continue
        cid = obj["case_id"]
        if cid in seen_ids:
            errors.append(f"{where}: duplicate case_id {cid} (first seen on line {seen_ids[cid]})")
            continue
        seen_ids[cid] = line_no
        norm_prompt = re.sub(r"\s+", " ", obj["user_prompt"].strip().lower())
        if norm_prompt in seen_prompts:
            errors.append(
                f"{where}: duplicate normalized user_prompt matching {seen_prompts[norm_prompt]}"
            )
            continue
        seen_prompts[norm_prompt] = cid
        cases.append(BenchmarkCase.from_dict(obj))

    if len(cases) < min_cases:
        errors.append(f"Dataset contains {len(cases)} valid cases, fewer than required {min_cases}")

    cat_counts = Counter(c.category for c in cases)
    if require_all_categories:
        missing_cats = [cat for cat in CATEGORIES if cat_counts[cat] == 0]
        if missing_cats:
            errors.append(f"Dataset missing required categories: {missing_cats}")

    if cases and min_edge_ratio > 0:
        edge_count = sum(1 for c in cases if c.is_negative_or_edge_case)
        ratio = edge_count / len(cases)
        if ratio < min_edge_ratio:
            errors.append(
                f"Negative/edge/trap ratio {ratio:.2%} ({edge_count}/{len(cases)}) below TEST-008 minimum {min_edge_ratio:.0%}"
            )

    if metadata_path is not None:
        if not metadata_path.is_file():
            errors.append(f"Metadata manifest not found: {metadata_path}")
        else:
            try:
                meta = json.loads(metadata_path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"Invalid metadata manifest {metadata_path}: {exc}")
            else:
                actual_sha = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
                if meta.get("sha256") != actual_sha:
                    errors.append(
                        f"Dataset SHA-256 mismatch: manifest={meta.get('sha256')}, actual={actual_sha}"
                    )
                if meta.get("total_cases") != len(cases):
                    errors.append(
                        f"Manifest total_cases={meta.get('total_cases')} does not match actual {len(cases)}"
                    )
                if meta.get("dataset_version") != BENCHMARK_VERSION:
                    errors.append(f"Manifest dataset_version mismatch: {meta.get('dataset_version')!r}")
                if meta.get("rubric_version") != RUBRIC_VERSION:
                    errors.append(f"Manifest rubric_version mismatch: {meta.get('rubric_version')!r}")
                if meta.get("category_counts") != dict(cat_counts):
                    errors.append("Manifest category_counts does not match actual dataset counts")
                if not isinstance(meta.get("provenance_attestation"), str) or len(meta["provenance_attestation"].strip()) < 20:
                    errors.append("Manifest missing valid provenance_attestation (SEC-005)")

    if errors:
        joined = "\n  - ".join(errors)
        raise BenchmarkValidationError(f"Benchmark validation failed ({len(errors)} issue(s)):\n  - {joined}")
    return cases


def load_and_validate_rubric(rubric_path: Path) -> dict[str, Any]:
    """Validate the machine-readable rubric JSON."""
    if not rubric_path.is_file():
        raise BenchmarkValidationError(f"Rubric file not found: {rubric_path}")
    try:
        rubric = json.loads(rubric_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BenchmarkValidationError(f"Invalid rubric JSON {rubric_path}: {exc}") from exc

    errors: list[str] = []
    if rubric.get("rubric_version") != RUBRIC_VERSION:
        errors.append(f"rubric_version must be {RUBRIC_VERSION!r}")
    scale = rubric.get("scale", {})
    if scale.get("min") != 1 or scale.get("max") != 5 or scale.get("non_applicable_token") != "N/A":
        errors.append("Rubric scale must define min=1, max=5, non_applicable_token='N/A'")
    rules = rubric.get("scoring_rules", {})
    if rules.get("no_single_aggregate_score") is not True:
        errors.append("Rubric must prohibit collapsing into a single aggregate score")
    if rules.get("report_critical_failures_separately") is not True:
        errors.append("Rubric must require separate critical-failure reporting")
    dims = rubric.get("dimensions", {})
    for dim in EVALUATION_DIMENSIONS:
        entry = dims.get(dim)
        if not isinstance(entry, dict):
            errors.append(f"Rubric missing dimension {dim!r}")
            continue
        for key, min_len in (("label", 3), ("measures", 10), ("evidence_to_inspect", 10)):
            if not isinstance(entry.get(key), str) or len(entry[key].strip()) < min_len:
                errors.append(f"Rubric dimension {dim!r} missing/short field {key!r}")
        anchors = entry.get("anchors", {})
        for score_key in ("1", "2", "3", "4", "5"):
            if not isinstance(anchors.get(score_key), str) or len(anchors[score_key].strip()) < 15:
                errors.append(f"Rubric dimension {dim!r} missing/short anchor {score_key!r}")
    if not rubric.get("global_critical_failures"):
        errors.append("Rubric must define global_critical_failures")
    disagree = rubric.get("disagreement_resolution", {})
    if not isinstance(disagree.get("steps"), list) or len(disagree["steps"]) < 3:
        errors.append("Rubric must document disagreement_resolution steps")

    if errors:
        raise BenchmarkValidationError("Rubric validation failed:\n  - " + "\n  - ".join(errors))
    return rubric


def dataset_summary(cases: list[BenchmarkCase]) -> dict[str, Any]:
    """Return descriptive counts for a validated dataset."""
    cat_counts = dict(sorted(Counter(c.category for c in cases).items()))
    diff_counts = dict(sorted(Counter(c.difficulty for c in cases).items()))
    method_counts = dict(sorted(Counter(c.evaluation_method for c in cases).items()))
    task_counts = dict(sorted(Counter(c.task_type for c in cases).items()))
    edge_count = sum(1 for c in cases if c.is_negative_or_edge_case)
    return {
        "total_cases": len(cases),
        "categories": len(cat_counts),
        "category_counts": cat_counts,
        "difficulty_counts": diff_counts,
        "evaluation_method_counts": method_counts,
        "task_type_counts": task_counts,
        "negative_or_edge_case_count": edge_count,
        "negative_or_edge_case_percent": round(100.0 * edge_count / len(cases), 2) if cases else 0.0,
        "total_deterministic_checks": sum(len(c.deterministic_checks) for c in cases),
    }
