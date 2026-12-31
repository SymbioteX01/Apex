"""Reproducible evaluation session creation and schedule generation."""

from __future__ import annotations

import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    BENCHMARK_VERSION,
    CONDITIONS,
    RUBRIC_VERSION,
    BenchmarkCase,
    BenchmarkValidationError,
    ConditionSpec,
)


def create_session(
    *,
    session_id: str,
    cases: list[BenchmarkCase],
    conditions: dict[str, ConditionSpec],
    dataset_sha256: str,
    provider: str,
    model_id: str,
    system_env: str,
    generation_settings: dict[str, Any],
    tool_config: dict[str, Any],
    trials_per_case: int = 3,
    seed: int = 20261225,
    selected_conditions: tuple[str, ...] = CONDITIONS,
    evaluator_notes: str = "",
    confounders: list[str] | None = None,
    created_at: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Build a reproducible session manifest and randomized execution schedule."""
    if not session_id or not session_id.strip():
        raise BenchmarkValidationError("session_id must be non-empty")
    if isinstance(trials_per_case, bool) or trials_per_case < 1:
        raise BenchmarkValidationError(f"trials_per_case must be >= 1, got {trials_per_case!r}")
    if not cases:
        raise BenchmarkValidationError("Cannot create a session with zero cases")
    if not selected_conditions:
        raise BenchmarkValidationError("At least one condition is required")
    for cid in selected_conditions:
        if cid not in conditions:
            raise BenchmarkValidationError(f"Unknown condition {cid!r}")
    for field_name, val in (("provider", provider), ("model_id", model_id), ("system_env", system_env)):
        if not isinstance(val, str) or not val.strip():
            raise BenchmarkValidationError(f"{field_name} must be a non-empty string")

    rng = random.Random(seed)
    ts = created_at or datetime.now(timezone.utc).isoformat()

    # Randomize case order per trial and condition order inside every (case, trial).
    schedule: list[dict[str, Any]] = []
    exec_index = 1
    for trial in range(1, trials_per_case + 1):
        trial_cases = list(cases)
        rng.shuffle(trial_cases)
        for case in trial_cases:
            cond_order = list(selected_conditions)
            rng.shuffle(cond_order)
            for cid in cond_order:
                slot_seed_input = f"{session_id}|{case.case_id}|{cid}|{trial}|{seed}"
                slot_id = "SLOT-" + hashlib.sha256(slot_seed_input.encode("utf-8")).hexdigest()[:12].upper()
                schedule.append(
                    {
                        "execution_order": exec_index,
                        "slot_id": slot_id,
                        "session_id": session_id,
                        "case_id": case.case_id,
                        "category": case.category,
                        "condition": cid,
                        "trial_number": trial,
                        "user_prompt": case.user_prompt,
                        "scenario_context": case.scenario_context,
                        "expected_instruction_sha256": conditions[cid].actual_sha256,
                        "provider": provider,
                        "model_id": model_id,
                        "system_env": system_env,
                        "generation_settings": dict(generation_settings),
                        "tool_config": dict(tool_config),
                    }
                )
                exec_index += 1

    manifest = {
        "session_id": session_id,
        "created_at": ts,
        "dataset_version": BENCHMARK_VERSION,
        "dataset_sha256": dataset_sha256,
        "rubric_version": RUBRIC_VERSION,
        "seed": seed,
        "randomization_strategy": "seeded_case_order_per_trial_and_within_case_condition_shuffle",
        "trials_per_case": trials_per_case,
        "case_count": len(cases),
        "case_ids": [c.case_id for c in cases],
        "selected_conditions": list(selected_conditions),
        "expected_slot_count": len(schedule),
        "conditions": {
            cid: {
                "label": conditions[cid].label,
                "package_version": conditions[cid].package_version,
                "payload_path": conditions[cid].payload_path,
                "payload_sha256": conditions[cid].actual_sha256,
                "payload_char_count_lf": conditions[cid].expected_char_count_lf,
            }
            for cid in selected_conditions
        },
        "environment": {
            "provider": provider,
            "model_id": model_id,
            "system_env": system_env,
            "generation_settings": dict(generation_settings),
            "tool_config": dict(tool_config),
        },
        "evaluator_notes": evaluator_notes,
        "confounders": list(confounders or []),
        "single_trial_warning": trials_per_case == 1,
    }
    return manifest, schedule


def write_session_artifacts(
    output_dir: Path,
    manifest: dict[str, Any],
    schedule: list[dict[str, Any]],
) -> tuple[Path, Path]:
    """Write session_manifest.json and prompts_schedule.jsonl to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "session_manifest.json"
    schedule_path = output_dir / "prompts_schedule.jsonl"

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    sched_text = "\n".join(json.dumps(row, ensure_ascii=False) for row in schedule) + "\n"
    schedule_path.write_text(sched_text, encoding="utf-8", newline="\n")
    return manifest_path, schedule_path


def load_session_manifest(path: Path) -> dict[str, Any]:
    """Load and sanity-check a session manifest JSON file."""
    if not path.is_file():
        raise BenchmarkValidationError(f"Session manifest not found: {path}")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BenchmarkValidationError(f"Invalid session manifest {path}: {exc}") from exc
    for key in ("session_id", "dataset_version", "case_ids", "selected_conditions", "trials_per_case", "expected_slot_count"):
        if key not in manifest:
            raise BenchmarkValidationError(f"Session manifest missing required field {key!r}")
    return manifest
