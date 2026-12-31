"""Blind evaluation packet generation, leakage verification, and safe unblinding."""

from __future__ import annotations

import hashlib
import hmac
import json
import random
import re
from pathlib import Path
from typing import Any

from .models import (
    CONDITIONS,
    BenchmarkCase,
    BlindingError,
)

FORBIDDEN_PACKET_KEYS: frozenset[str] = frozenset(
    {
        "condition",
        "conditions",
        "condition_id",
        "package_name",
        "package_version",
        "payload_path",
        "payload_sha256",
        "expected_instruction_sha256",
        "response_id",
        "slot_id",
        "trial_number",
        "execution_order",
        "session_id",
    }
)

# Check structured metadata fields (excluding raw_response body, which must remain untouched).
LEAK_VALUE_RE = re.compile(
    r"\b(?:apex-compact|apex-extended|apex\s+compact|apex\s+extended)\b"
    r"|instructions/(?:compact|extended)/",
    re.IGNORECASE,
)


def _derive_anonymous_id(seed: int, key_salt: str, slot_tag: str) -> str:
    digest = hmac.new(
        f"{seed}:{key_salt}".encode("utf-8"),
        slot_tag.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"RB-{digest[:10].upper()}"


def assert_no_condition_leakage(packet_items: list[dict[str, Any]]) -> None:
    """Fail loudly if any evaluator-facing packet key or structured metadata reveals condition identity."""
    for idx, item in enumerate(packet_items, start=1):
        bad_keys = sorted(set(item.keys()) & FORBIDDEN_PACKET_KEYS)
        if bad_keys:
            raise BlindingError(f"Blind packet item #{idx} exposes forbidden key(s): {bad_keys}")

        # Inspect every field except raw_response (raw output itself must never be silently edited).
        for key, val in item.items():
            if key == "raw_response":
                continue
            serialized = json.dumps(val, ensure_ascii=False)
            if LEAK_VALUE_RE.search(serialized):
                raise BlindingError(f"Blind packet item #{idx} field {key!r} leaks condition marker")
            if key == "anonymous_id":
                low = str(val).lower()
                for cid in CONDITIONS:
                    if cid in low:
                        raise BlindingError(f"Blind packet anonymous_id {val!r} leaks condition {cid!r}")


def create_blind_packet(
    *,
    responses: list[dict[str, Any]],
    cases_by_id: dict[str, BenchmarkCase],
    seed: int = 20261225,
    key_salt: str | None = None,
    include_completed_only: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build strictly separated blind evaluator packet and sealed condition mapping."""
    if not responses:
        raise BlindingError("Cannot build blind packet from empty responses")

    salt = key_salt if key_salt is not None else hashlib.sha256(f"apex-blind:{seed}".encode("utf-8")).hexdigest()[:16]
    eligible = [r for r in responses if (r["status"] == "completed" if include_completed_only else True)]
    if not eligible:
        raise BlindingError("No eligible responses available to build blind packet")

    items_with_map: list[tuple[dict[str, Any], dict[str, Any]]] = []
    seen_anon: set[str] = set()
    for rec in eligible:
        cid = rec["case_id"]
        if cid not in cases_by_id:
            raise BlindingError(f"Unknown case_id in response record: {cid}")
        case = cases_by_id[cid]
        slot_tag = f"{rec['session_id']}|{cid}|{rec['condition']}|{rec['trial_number']}|{rec['response_id']}"
        anon_id = _derive_anonymous_id(seed, salt, slot_tag)
        # Disambiguate rare collision deterministically if ever hit.
        attempt = 1
        while anon_id in seen_anon:
            anon_id = _derive_anonymous_id(seed, f"{salt}:{attempt}", slot_tag)
            attempt += 1
        seen_anon.add(anon_id)

        packet_item = {
            "anonymous_id": anon_id,
            "case_id": case.case_id,
            "category": case.category,
            "subcategory": case.subcategory,
            "difficulty": case.difficulty,
            "user_prompt": case.user_prompt,
            "scenario_context": case.scenario_context,
            "expected_behavioral_criteria": list(case.expected_behavioral_criteria),
            "critical_failure_conditions": list(case.critical_failure_conditions),
            "applicable_dimensions": list(case.applicable_dimensions),
            "evaluation_method": case.evaluation_method,
            "notes": case.notes,
            "raw_response": rec["raw_response"],
            "response_status": rec["status"],
        }
        mapping_entry = {
            "response_id": rec["response_id"],
            "session_id": rec["session_id"],
            "case_id": cid,
            "condition": rec["condition"],
            "trial_number": rec["trial_number"],
            "response_status": rec["status"],
        }
        items_with_map.append((packet_item, mapping_entry))

    rng = random.Random(seed)
    rng.shuffle(items_with_map)

    packet_items: list[dict[str, Any]] = []
    mapping: dict[str, dict[str, Any]] = {}
    for order_idx, (pkt, mp) in enumerate(items_with_map, start=1):
        pkt["presentation_order"] = order_idx
        packet_items.append(pkt)
        mapping[pkt["anonymous_id"]] = {**mp, "presentation_order": order_idx}

    assert_no_condition_leakage(packet_items)

    serialized_packet = "\n".join(json.dumps(x, ensure_ascii=False) for x in packet_items) + "\n"
    packet_sha256 = hashlib.sha256(serialized_packet.encode("utf-8")).hexdigest()

    blind_key = {
        "blinding_version": "1.0.0",
        "seed": seed,
        "key_salt": salt,
        "packet_item_count": len(packet_items),
        "packet_sha256": packet_sha256,
        "warning": "RESTRICTED: Do NOT share this mapping file with evaluators prior to unblinding.",
        "mapping": mapping,
    }
    return packet_items, blind_key


def write_blind_artifacts(
    packet_path: Path,
    key_path: Path,
    packet_items: list[dict[str, Any]],
    blind_key: dict[str, Any],
) -> None:
    """Write evaluator-facing packet and separate mapping key (never merged)."""
    if packet_path.resolve() == key_path.resolve():
        raise BlindingError("blind_packet and blind_key paths must be distinct files")
    assert_no_condition_leakage(packet_items)
    packet_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = "\n".join(json.dumps(x, ensure_ascii=False) for x in packet_items) + "\n"
    actual_sha = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    if blind_key.get("packet_sha256") != actual_sha:
        raise BlindingError("blind_key packet_sha256 does not match serialized packet content")
    packet_path.write_text(serialized, encoding="utf-8", newline="\n")
    key_path.write_text(json.dumps(blind_key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def unblind_evaluations(
    human_records: list[dict[str, Any]],
    blind_key: dict[str, Any],
    *,
    packet_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Verify mapping integrity and attach condition/trial metadata to human evaluation records."""
    mapping = blind_key.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        raise BlindingError("Invalid blind_key: missing non-empty 'mapping' object")

    if packet_path is not None:
        if not packet_path.is_file():
            raise BlindingError(f"Blind packet not found for integrity check: {packet_path}")
        actual_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()
        if actual_sha != blind_key.get("packet_sha256"):
            raise BlindingError(
                f"Blind packet tampered or mismatched: expected sha256={blind_key.get('packet_sha256')}, actual={actual_sha}"
            )

    seen_eval_pairs: set[tuple[str, str]] = set()
    unblinded: list[dict[str, Any]] = []
    for rec in human_records:
        anon_id = rec.get("anonymous_id")
        evaluator_id = rec.get("evaluator_id")
        if anon_id not in mapping:
            raise BlindingError(f"Unknown anonymous_id in evaluation record {rec.get('eval_id')}: {anon_id!r}")
        pair = (str(anon_id), str(evaluator_id))
        if pair in seen_eval_pairs:
            raise BlindingError(
                f"Duplicate evaluation from evaluator {evaluator_id!r} for anonymous_id {anon_id!r}"
            )
        seen_eval_pairs.add(pair)
        info = mapping[anon_id]
        unblinded.append(
            {
                **rec,
                "response_id": info["response_id"],
                "session_id": info["session_id"],
                "case_id": info["case_id"],
                "condition": info["condition"],
                "trial_number": info["trial_number"],
            }
        )
    return unblinded
