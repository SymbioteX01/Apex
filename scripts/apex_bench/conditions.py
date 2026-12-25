"""Experiment condition management and payload integrity verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .models import (
    CONDITIONS,
    BenchmarkValidationError,
    ComparabilityError,
    ConditionSpec,
)


def load_conditions(repo_root: Path, conditions_path: Path | None = None) -> dict[str, ConditionSpec]:
    """Load baseline, compact, and extended conditions and verify exact payload SHA-256 hashes."""
    cfg_path = conditions_path or (repo_root / "evaluation" / "baselines" / "conditions.json")
    if not cfg_path.is_file():
        raise BenchmarkValidationError(f"Conditions config not found: {cfg_path}")
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BenchmarkValidationError(f"Invalid conditions JSON {cfg_path}: {exc}") from exc

    raw_conditions = cfg.get("conditions")
    if not isinstance(raw_conditions, dict):
        raise BenchmarkValidationError("conditions.json missing 'conditions' object")

    errors: list[str] = []
    specs: dict[str, ConditionSpec] = {}
    for cid in CONDITIONS:
        entry = raw_conditions.get(cid)
        if not isinstance(entry, dict):
            errors.append(f"Missing required condition: {cid!r}")
            continue

        rel_path = entry.get("payload_path")
        expected_sha = entry.get("expected_sha256")
        expected_len = entry.get("expected_char_count_lf", 0)
        payload_text: str | None = None
        actual_sha: str | None = None

        if cid == "baseline":
            if rel_path is not None or expected_sha is not None:
                errors.append("baseline condition must have payload_path=null and expected_sha256=null")
        else:
            if not isinstance(rel_path, str) or not rel_path:
                errors.append(f"{cid}: missing payload_path")
            else:
                target = (repo_root / rel_path).resolve()
                try:
                    target.relative_to(repo_root.resolve())
                except ValueError:
                    errors.append(f"{cid}: payload_path escapes repo root: {rel_path}")
                else:
                    if not target.is_file():
                        errors.append(f"{cid}: payload file not found: {rel_path}")
                    else:
                        raw_bytes = target.read_bytes()
                        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
                        if expected_sha and actual_sha != expected_sha.lower():
                            errors.append(
                                f"{cid}: payload SHA-256 mismatch for {rel_path}: "
                                f"expected={expected_sha.lower()}, actual={actual_sha}"
                            )
                        payload_text = raw_bytes.decode("utf-8")
                        if expected_len and len(payload_text) != expected_len:
                            errors.append(
                                f"{cid}: payload LF char count mismatch for {rel_path}: "
                                f"expected={expected_len}, actual={len(payload_text)}"
                            )

        specs[cid] = ConditionSpec(
            condition_id=cid,
            label=entry.get("label", cid),
            description=entry.get("description", ""),
            package_name=entry.get("package_name"),
            package_version=str(entry.get("package_version", "unknown")),
            payload_path=rel_path,
            expected_sha256=expected_sha.lower() if isinstance(expected_sha, str) else None,
            expected_char_count_lf=int(expected_len),
            payload_text=payload_text,
            actual_sha256=actual_sha,
        )

    if errors:
        raise BenchmarkValidationError("Condition validation failed:\n  - " + "\n  - ".join(errors))
    return specs


def check_comparability(records: list[dict[str, Any]], *, strict: bool = False) -> list[str]:
    """Detect confounding differences across response records (models, providers, tools, settings)."""
    if not records:
        return []

    warnings: list[str] = []
    providers = sorted({str(r.get("provider", "")) for r in records})
    models = sorted({str(r.get("model_id", "")) for r in records})
    tool_configs = sorted({json.dumps(r.get("tool_config", {}), sort_keys=True) for r in records})
    gen_settings = sorted({json.dumps(r.get("generation_settings", {}), sort_keys=True) for r in records})
    system_envs = sorted({str(r.get("system_env", "")) for r in records})

    if len(providers) > 1:
        warnings.append(f"Mixed providers detected (not controlled): {providers}")
    if len(models) > 1:
        warnings.append(f"Mixed model_id values detected (not controlled): {models}")
    if len(tool_configs) > 1:
        warnings.append(f"Mixed tool_config values detected (not controlled): {len(tool_configs)} distinct configs")
    if len(gen_settings) > 1:
        warnings.append(f"Mixed generation_settings detected (potential confounder): {len(gen_settings)} distinct configs")
    if len(system_envs) > 1:
        warnings.append(f"Mixed system_env values detected (potential confounder): {system_envs}")

    if strict and warnings:
        raise ComparabilityError("Comparability check failed:\n  - " + "\n  - ".join(warnings))
    return warnings
