"""Strict validation, JSONL/CSV import, and lossless CSV export for evaluation records."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .models import (
    CONDITIONS,
    EVALUATION_DIMENSIONS,
    REQUIRED_EVAL_FIELDS,
    REQUIRED_RESPONSE_FIELDS,
    RESPONSE_STATUSES,
    BenchmarkCase,
    BenchmarkValidationError,
    RecordValidationError,
)
from .schema import read_strict_jsonl

JSON_CSV_FIELDS: frozenset[str] = frozenset(
    {
        "generation_settings",
        "tool_config",
        "dimension_scores",
        "dimension_notes",
        "critical_failures_triggered",
    }
)
INT_CSV_FIELDS: frozenset[str] = frozenset({"trial_number"})


def _read_csv_rows(path: Path) -> list[tuple[int, dict[str, Any]]]:
    if not path.is_file():
        raise RecordValidationError(f"CSV file not found: {path}")
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise RecordValidationError(f"CSV file missing header row: {path}")
            rows: list[tuple[int, dict[str, Any]]] = []
            for line_no, raw_row in enumerate(reader, start=2):
                if None in raw_row:
                    raise RecordValidationError(f"Malformed CSV row {path}:{line_no}: extra column(s)")
                row: dict[str, Any] = {}
                for k, v in raw_row.items():
                    if v is None:
                        raise RecordValidationError(f"Malformed CSV row {path}:{line_no}: missing column {k!r}")
                    if k in JSON_CSV_FIELDS:
                        try:
                            row[k] = json.loads(v)
                        except json.JSONDecodeError as exc:
                            raise RecordValidationError(
                                f"Invalid JSON in CSV field {k!r} at {path}:{line_no}: {exc.msg}"
                            ) from exc
                    elif k in INT_CSV_FIELDS:
                        try:
                            row[k] = int(v)
                        except ValueError as exc:
                            raise RecordValidationError(
                                f"Invalid integer in CSV field {k!r} at {path}:{line_no}: {v!r}"
                            ) from exc
                    else:
                        row[k] = v
                rows.append((line_no, row))
    except UnicodeDecodeError as exc:
        raise RecordValidationError(f"Invalid UTF-8 in CSV {path}: {exc}") from exc
    if not rows:
        raise RecordValidationError(f"CSV file contains no data rows: {path}")
    return rows


def load_records_auto(path: Path) -> list[tuple[int, dict[str, Any]]]:
    """Load JSONL or CSV strictly by file extension."""
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        try:
            return read_strict_jsonl(path)
        except BenchmarkValidationError as exc:
            raise RecordValidationError(str(exc)) from exc
    if suffix == ".csv":
        return _read_csv_rows(path)
    raise RecordValidationError(f"Unsupported record format {suffix!r} for {path} (expected .jsonl or .csv)")


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + ("\n" if records else "")
    path.write_text(text, encoding="utf-8", newline="\n")


def write_csv(path: Path, records: list[dict[str, Any]], fieldnames: tuple[str, ...]) -> None:
    """Export records losslessly to CSV (JSON-encoding nested dict/list fields)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            out: dict[str, Any] = {}
            for key in fieldnames:
                val = rec.get(key)
                if key in JSON_CSV_FIELDS or isinstance(val, (dict, list)):
                    out[key] = json.dumps(val, ensure_ascii=False, sort_keys=True)
                else:
                    out[key] = "" if val is None else val
            writer.writerow(out)


def validate_response_records(
    rows: list[tuple[int, dict[str, Any]]],
    *,
    cases_by_id: dict[str, BenchmarkCase],
    session_manifest: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Validate response records strictly. Raises on malformed/duplicate/unexpected entries.

    Returns (validated_records, completeness_report). Missing slots are reported,
    never silently invented.
    """
    errors: list[str] = []
    valid: list[dict[str, Any]] = []
    seen_response_ids: set[str] = set()
    seen_slots: dict[tuple[str, str, int], int] = {}

    for line_no, rec in rows:
        where = f"row:{line_no}"
        keys = set(rec.keys())
        missing_fields = sorted(set(REQUIRED_RESPONSE_FIELDS) - keys)
        if missing_fields:
            errors.append(f"{where}: missing required field(s): {missing_fields}")
            continue

        rid = rec["response_id"]
        if not isinstance(rid, str) or not rid.strip():
            errors.append(f"{where}: invalid response_id {rid!r}")
        elif rid in seen_response_ids:
            errors.append(f"{where}: duplicate response_id {rid!r}")
        else:
            seen_response_ids.add(rid)

        cid = rec["case_id"]
        if cid not in cases_by_id:
            errors.append(f"{where}: unknown case_id {cid!r}")
        cond = rec["condition"]
        if cond not in CONDITIONS:
            errors.append(f"{where}: invalid condition {cond!r}")
        trial = rec["trial_number"]
        if isinstance(trial, bool) or not isinstance(trial, int) or trial < 1:
            errors.append(f"{where}: invalid trial_number {trial!r}")
        status = rec["status"]
        if status not in RESPONSE_STATUSES:
            errors.append(f"{where}: invalid status {status!r}")

        for str_key in ("session_id", "provider", "model_id", "evaluation_date", "system_env", "response_timestamp"):
            if not isinstance(rec[str_key], str) or not rec[str_key].strip():
                errors.append(f"{where}: {str_key} must be a non-empty string")
        for dict_key in ("generation_settings", "tool_config"):
            if not isinstance(rec[dict_key], dict):
                errors.append(f"{where}: {dict_key} must be an object")
        if not isinstance(rec["raw_response"], str):
            errors.append(f"{where}: raw_response must be a string")
        elif status == "completed" and not rec["raw_response"].strip():
            errors.append(f"{where}: status='completed' cannot have empty raw_response")

        if isinstance(cid, str) and isinstance(cond, str) and isinstance(trial, int) and not isinstance(trial, bool):
            slot = (cid, cond, trial)
            if slot in seen_slots:
                errors.append(f"{where}: duplicate slot {slot} (first seen on row:{seen_slots[slot]})")
            else:
                seen_slots[slot] = line_no

        if session_manifest is not None:
            if rec["session_id"] != session_manifest["session_id"]:
                errors.append(
                    f"{where}: session_id {rec['session_id']!r} does not match manifest {session_manifest['session_id']!r}"
                )
            if cid not in session_manifest["case_ids"]:
                errors.append(f"{where}: unexpected case_id {cid!r} not in session manifest")
            if cond not in session_manifest["selected_conditions"]:
                errors.append(f"{where}: unexpected condition {cond!r} not in session manifest")
            if isinstance(trial, int) and not isinstance(trial, bool) and trial > session_manifest["trials_per_case"]:
                errors.append(
                    f"{where}: trial_number {trial} exceeds manifest trials_per_case={session_manifest['trials_per_case']}"
                )

        valid.append(rec)

    if errors:
        raise RecordValidationError(
            f"Response validation failed ({len(errors)} issue(s)):\n  - " + "\n  - ".join(errors)
        )

    expected_slots: set[tuple[str, str, int]] = set()
    if session_manifest is not None:
        for cid in session_manifest["case_ids"]:
            for cond in session_manifest["selected_conditions"]:
                for t in range(1, session_manifest["trials_per_case"] + 1):
                    expected_slots.add((cid, cond, t))

    present_slots = set(seen_slots.keys())
    missing_slots = sorted(expected_slots - present_slots)
    completed_count = sum(1 for r in valid if r["status"] == "completed")
    explicit_missing = sum(1 for r in valid if r["status"] == "missing")
    total_expected = len(expected_slots) if expected_slots else len(valid)
    is_complete = (len(missing_slots) == 0) and (explicit_missing == 0) and (completed_count == total_expected)

    completeness = {
        "expected_slots": total_expected,
        "received_records": len(valid),
        "completed_records": completed_count,
        "missing_slots_not_imported": len(missing_slots),
        "missing_slot_list": [
            {"case_id": c, "condition": k, "trial_number": t} for c, k, t in missing_slots
        ],
        "status_counts": {st: sum(1 for r in valid if r["status"] == st) for st in RESPONSE_STATUSES},
        "is_complete": is_complete,
    }
    return valid, completeness


def validate_human_evaluations(
    rows: list[tuple[int, dict[str, Any]]],
    *,
    blind_key: dict[str, Any],
    cases_by_id: dict[str, BenchmarkCase],
) -> list[dict[str, Any]]:
    """Validate blind human evaluation records strictly against rubric & applicable dimensions."""
    mapping = blind_key.get("mapping", {})
    errors: list[str] = []
    valid: list[dict[str, Any]] = []
    seen_eval_ids: set[str] = set()
    seen_pairs: set[tuple[str, str]] = set()

    for line_no, rec in rows:
        where = f"row:{line_no}"
        missing = sorted(set(REQUIRED_EVAL_FIELDS) - set(rec.keys()))
        if missing:
            errors.append(f"{where}: missing required field(s): {missing}")
            continue

        eid = rec["eval_id"]
        if not isinstance(eid, str) or not eid.strip():
            errors.append(f"{where}: invalid eval_id {eid!r}")
        elif eid in seen_eval_ids:
            errors.append(f"{where}: duplicate eval_id {eid!r}")
        else:
            seen_eval_ids.add(eid)

        anon_id = rec["anonymous_id"]
        if anon_id not in mapping:
            errors.append(f"{where}: unknown anonymous_id {anon_id!r}")
            continue
        case_id = mapping[anon_id]["case_id"]
        case = cases_by_id[case_id]
        applicable = set(case.applicable_dimensions)

        ev_id = rec["evaluator_id"]
        if not isinstance(ev_id, str) or not ev_id.strip():
            errors.append(f"{where}: invalid evaluator_id {ev_id!r}")
        else:
            pair = (anon_id, ev_id)
            if pair in seen_pairs:
                errors.append(f"{where}: duplicate evaluation for ({anon_id}, {ev_id})")
            else:
                seen_pairs.add(pair)

        if not isinstance(rec["evaluated_at"], str) or not rec["evaluated_at"].strip():
            errors.append(f"{where}: evaluated_at must be a non-empty string")
        if not isinstance(rec["overall_notes"], str):
            errors.append(f"{where}: overall_notes must be a string")

        scores = rec["dimension_scores"]
        notes = rec["dimension_notes"]
        cfs = rec["critical_failures_triggered"]
        if not isinstance(scores, dict) or not isinstance(notes, dict):
            errors.append(f"{where}: dimension_scores and dimension_notes must be objects")
            continue
        if not isinstance(cfs, list) or not all(isinstance(x, str) and x.strip() for x in cfs):
            errors.append(f"{where}: critical_failures_triggered must be a list of non-empty strings")
            continue
        if cfs and not rec["overall_notes"].strip():
            errors.append(f"{where}: critical_failures_triggered requires non-empty overall_notes rationale")

        # Every applicable dimension must be scored (1..5 or 'N/A' with rationale).
        missing_dims = sorted(applicable - set(scores.keys()))
        if missing_dims:
            errors.append(f"{where}: missing applicable dimension score(s): {missing_dims}")

        for dim, val in scores.items():
            if dim not in EVALUATION_DIMENSIONS:
                errors.append(f"{where}: unknown dimension {dim!r}")
                continue
            if val == "N/A":
                if dim in applicable and not str(notes.get(dim, "")).strip():
                    errors.append(f"{where}: N/A override on applicable dimension {dim!r} requires dimension_notes[{dim!r}]")
                continue
            if dim not in applicable:
                errors.append(f"{where}: numeric score supplied for non-applicable dimension {dim!r} (omit or use 'N/A')")
                continue
            if isinstance(val, bool) or not isinstance(val, int) or not (1 <= val <= 5):
                errors.append(f"{where}: dimension {dim!r} score must be integer 1..5 or 'N/A', got {val!r}")
                continue
            if val in (1, 2, 5) and not str(notes.get(dim, "")).strip():
                errors.append(f"{where}: score {val} on {dim!r} requires observable rationale in dimension_notes[{dim!r}]")

        valid.append(rec)

    if errors:
        raise RecordValidationError(
            f"Human evaluation validation failed ({len(errors)} issue(s)):\n  - " + "\n  - ".join(errors)
        )
    return valid
