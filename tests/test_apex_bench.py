"""Comprehensive unit and integration tests for APEX-Bench v1 (offline, stdlib only)."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.apex_bench.analysis import analyze_run, compute_inter_rater_agreement, render_markdown_report  # noqa: E402
from scripts.apex_bench.blinding import (  # noqa: E402
    FORBIDDEN_PACKET_KEYS,
    assert_no_condition_leakage,
    create_blind_packet,
    unblind_evaluations,
    write_blind_artifacts,
)
from scripts.apex_bench.cli import main as cli_main  # noqa: E402
from scripts.apex_bench.conditions import check_comparability, load_conditions  # noqa: E402
from scripts.apex_bench.deterministic import run_case_checks, run_check  # noqa: E402
from scripts.apex_bench.io_utils import (  # noqa: E402
    load_records_auto,
    validate_human_evaluations,
    validate_response_records,
    write_csv,
    write_jsonl,
)
from scripts.apex_bench.models import (  # noqa: E402
    CATEGORIES,
    CONDITIONS,
    EVALUATION_DIMENSIONS,
    REQUIRED_EVAL_FIELDS,
    REQUIRED_RESPONSE_FIELDS,
    BenchmarkValidationError,
    BlindingError,
    ComparabilityError,
    DeterministicCheckSpec,
    RecordValidationError,
)
from scripts.apex_bench.schema import (  # noqa: E402
    dataset_summary,
    load_and_validate_dataset,
    load_and_validate_rubric,
    validate_case_dict,
)
from scripts.apex_bench.session import create_session, write_session_artifacts  # noqa: E402
from scripts.apex_bench.stats import (  # noqa: E402
    binary_cohens_kappa,
    classify_paired_result,
    cohens_dz,
    describe_values,
    exact_sign_test_p,
    paired_bootstrap_ci_95,
    quadratic_weighted_kappa,
    wilson_ci_95,
)

DATASET_PATH = REPO_ROOT / "evaluation" / "datasets" / "apex-bench-v1.jsonl"
META_PATH = REPO_ROOT / "evaluation" / "datasets" / "apex-bench-v1.metadata.json"
RUBRIC_PATH = REPO_ROOT / "evaluation" / "rubrics" / "apex-bench-v1.json"


def _make_response(
    *,
    session_id: str,
    case_id: str,
    condition: str,
    trial: int,
    raw_response: str = "Synthetic test fixture response.",
    status: str = "completed",
    provider: str = "fixture-provider",
    model_id: str = "fixture-model-v1",
    tool_config: dict | None = None,
    gen_settings: dict | None = None,
) -> dict:
    return {
        "response_id": f"R-{case_id}-{condition}-T{trial}",
        "session_id": session_id,
        "case_id": case_id,
        "condition": condition,
        "trial_number": trial,
        "provider": provider,
        "model_id": model_id,
        "evaluation_date": "2026-12-25",
        "system_env": "offline-test-fixture",
        "generation_settings": gen_settings if gen_settings is not None else {"temperature": 0.0},
        "tool_config": tool_config if tool_config is not None else {"tools": "none"},
        "raw_response": raw_response,
        "response_timestamp": "2026-12-25T10:00:00Z",
        "status": status,
    }


def _make_eval(
    *,
    eval_id: str,
    anon_id: str,
    evaluator_id: str,
    applicable_dims: tuple[str, ...],
    score: int = 4,
    cfs: list[str] | None = None,
    overall_notes: str = "Synthetic fixture evaluation.",
    override_scores: dict | None = None,
    override_notes: dict | None = None,
) -> dict:
    scores = {d: score for d in applicable_dims}
    notes = {d: "Observed in synthetic fixture." for d in applicable_dims}
    if override_scores:
        scores.update(override_scores)
    if override_notes:
        notes.update(override_notes)
    return {
        "eval_id": eval_id,
        "anonymous_id": anon_id,
        "evaluator_id": evaluator_id,
        "evaluated_at": "2026-12-25T11:00:00Z",
        "dimension_scores": scores,
        "dimension_notes": notes,
        "critical_failures_triggered": list(cfs or []),
        "overall_notes": overall_notes,
    }


class TestDatasetAndRubricSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = load_and_validate_dataset(DATASET_PATH, META_PATH)
        cls.cases_by_id = {c.case_id: c for c in cls.cases}

    def test_dataset_completeness_and_balance(self) -> None:
        self.assertGreaterEqual(len(self.cases), 180)
        self.assertEqual(len(self.cases), 180)
        summary = dataset_summary(self.cases)
        self.assertEqual(summary["categories"], 12)
        for cat in CATEGORIES:
            self.assertEqual(summary["category_counts"][cat], 15, f"Category {cat} count mismatch")
        self.assertGreaterEqual(summary["negative_or_edge_case_percent"], 25.0)
        self.assertGreaterEqual(summary["total_deterministic_checks"], 100)

    def test_unique_ids_and_prompts(self) -> None:
        ids = [c.case_id for c in self.cases]
        self.assertEqual(len(ids), len(set(ids)))
        norm_prompts = [" ".join(c.user_prompt.lower().split()) for c in self.cases]
        self.assertEqual(len(norm_prompts), len(set(norm_prompts)))

    def test_rejects_missing_field_and_bad_enums(self) -> None:
        sample = copy.deepcopy(self.cases[0].raw)
        del sample["notes"]
        errs = validate_case_dict(sample, "bad")
        self.assertTrue(any("missing required field" in e for e in errs))

        bad = copy.deepcopy(self.cases[0].raw)
        bad["category"] = "nonexistent_cat"
        bad["difficulty"] = "impossible"
        bad["case_id"] = "WRONG-1"
        bad["applicable_dimensions"] = ["accuracy", "accuracy"]
        errs = validate_case_dict(bad, "bad2")
        self.assertTrue(any("invalid category" in e for e in errs))
        self.assertTrue(any("invalid difficulty" in e for e in errs))
        self.assertTrue(any("invalid case_id" in e for e in errs))
        self.assertTrue(any("duplicates" in e for e in errs))

    def test_rejects_invalid_check_and_method_mismatch(self) -> None:
        human_with_chk = copy.deepcopy(self.cases[0].raw)
        human_with_chk["evaluation_method"] = "human"
        errs = validate_case_dict(human_with_chk, "h")
        self.assertTrue(any("must not declare deterministic_checks" in e for e in errs))

        det_no_chk = copy.deepcopy(self.cases[0].raw)
        det_no_chk["evaluation_method"] = "deterministic"
        det_no_chk["deterministic_checks"] = []
        errs2 = validate_case_dict(det_no_chk, "d")
        self.assertTrue(any("requires at least one deterministic check" in e for e in errs2))

        bad_regex = copy.deepcopy(self.cases[0].raw)
        bad_regex["deterministic_checks"] = [
            {"check_id": "DC-BAD-1", "check_type": "regex_present", "description": "Broken regex.", "params": {"pattern": "[unclosed"}}
        ]
        errs3 = validate_case_dict(bad_regex, "r")
        self.assertTrue(any("invalid regex" in e for e in errs3))

    def test_rejects_secret_pattern_in_case(self) -> None:
        leaky = copy.deepcopy(self.cases[0].raw)
        # Constructed at runtime so static repo scanner does not flag this test file.
        fake_key = "AKIA" + "0123456789ABCDEF"
        leaky["notes"] = f"Accidentally pasted {fake_key} in evaluator notes."
        errs = validate_case_dict(leaky, "sec")
        self.assertTrue(any("AWS access key" in e for e in errs))

    def test_rejects_malformed_jsonl_and_duplicate_id_and_bad_hash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            bad_jsonl = tdir / "bad.jsonl"
            bad_jsonl.write_text('{"case_id": "AB-FACT-001"}\n{not valid json\n', encoding="utf-8")
            with self.assertRaises(BenchmarkValidationError) as ctx:
                load_and_validate_dataset(bad_jsonl, min_cases=1, require_all_categories=False, min_edge_ratio=0.0)
            self.assertIn("bad.jsonl:2", str(ctx.exception))

            blank_jsonl = tdir / "blank.jsonl"
            blank_jsonl.write_text(json.dumps(self.cases[0].raw) + "\n\n" + json.dumps(self.cases[1].raw) + "\n", encoding="utf-8")
            with self.assertRaises(BenchmarkValidationError) as ctx2:
                load_and_validate_dataset(blank_jsonl, min_cases=1, require_all_categories=False, min_edge_ratio=0.0)
            self.assertIn("blank line", str(ctx2.exception))

            dup_jsonl = tdir / "dup.jsonl"
            c2 = copy.deepcopy(self.cases[0].raw)
            c2["user_prompt"] = "A completely different prompt text for duplicate ID test."
            dup_jsonl.write_text(json.dumps(self.cases[0].raw) + "\n" + json.dumps(c2) + "\n", encoding="utf-8")
            with self.assertRaises(BenchmarkValidationError) as ctx3:
                load_and_validate_dataset(dup_jsonl, min_cases=1, require_all_categories=False, min_edge_ratio=0.0)
            self.assertIn("duplicate case_id", str(ctx3.exception))

            bad_meta = tdir / "meta.json"
            good_meta = json.loads(META_PATH.read_text(encoding="utf-8"))
            good_meta["sha256"] = "0" * 64
            bad_meta.write_text(json.dumps(good_meta), encoding="utf-8")
            with self.assertRaises(BenchmarkValidationError) as ctx4:
                load_and_validate_dataset(DATASET_PATH, bad_meta)
            self.assertIn("SHA-256 mismatch", str(ctx4.exception))

    def test_rubric_valid_and_rejects_missing_anchor(self) -> None:
        rubric = load_and_validate_rubric(RUBRIC_PATH)
        self.assertEqual(set(rubric["dimensions"].keys()), set(EVALUATION_DIMENSIONS))
        self.assertTrue(rubric["scoring_rules"]["no_single_aggregate_score"])
        with tempfile.TemporaryDirectory() as td:
            bad = copy.deepcopy(rubric)
            del bad["dimensions"]["accuracy"]["anchors"]["5"]
            p = Path(td) / "bad_rubric.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(BenchmarkValidationError):
                load_and_validate_rubric(p)


class TestConditionsAndSession(unittest.TestCase):
    def test_conditions_match_exact_payloads_and_hashes(self) -> None:
        conds = load_conditions(REPO_ROOT)
        self.assertEqual(set(conds.keys()), set(CONDITIONS))
        self.assertIsNone(conds["baseline"].payload_text)
        self.assertIsNone(conds["baseline"].actual_sha256)
        for cid in ("compact", "extended"):
            path = REPO_ROOT / conds[cid].payload_path  # type: ignore[operator]
            raw = path.read_bytes()
            self.assertEqual(conds[cid].actual_sha256, hashlib.sha256(raw).hexdigest())
            self.assertEqual(conds[cid].payload_text, raw.decode("utf-8"))

    def test_tampered_condition_hash_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg = json.loads((REPO_ROOT / "evaluation" / "baselines" / "conditions.json").read_text(encoding="utf-8"))
            cfg["conditions"]["compact"]["expected_sha256"] = "f" * 64
            p = Path(td) / "conditions.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(BenchmarkValidationError) as ctx:
                load_conditions(REPO_ROOT, p)
            self.assertIn("SHA-256 mismatch", str(ctx.exception))

    def test_session_reproducibility_and_randomization(self) -> None:
        cases = load_and_validate_dataset(DATASET_PATH, META_PATH)[:6]
        conds = load_conditions(REPO_ROOT)
        m1, s1 = create_session(
            session_id="s-1", cases=cases, conditions=conds, dataset_sha256="abc",
            provider="p", model_id="m1", system_env="env",
            generation_settings={"temperature": 0}, tool_config={"tools": "none"},
            trials_per_case=3, seed=12345, created_at="2026-12-25T00:00:00Z",
        )
        m2, s2 = create_session(
            session_id="s-1", cases=cases, conditions=conds, dataset_sha256="abc",
            provider="p", model_id="m1", system_env="env",
            generation_settings={"temperature": 0}, tool_config={"tools": "none"},
            trials_per_case=3, seed=12345, created_at="2026-12-25T00:00:00Z",
        )
        _m3, s3 = create_session(
            session_id="s-1", cases=cases, conditions=conds, dataset_sha256="abc",
            provider="p", model_id="m1", system_env="env",
            generation_settings={"temperature": 0}, tool_config={"tools": "none"},
            trials_per_case=3, seed=99999, created_at="2026-12-25T00:00:00Z",
        )
        self.assertEqual(m1["expected_slot_count"], 6 * 3 * 3)
        self.assertEqual(s1, s2)
        self.assertNotEqual([x["slot_id"] for x in s1], [x["slot_id"] for x in s3])
        # Verify condition order actually varies across case-trials.
        orders = {
            tuple(r["condition"] for r in s1 if r["case_id"] == c.case_id and r["trial_number"] == t)
            for c in cases for t in (1, 2, 3)
        }
        self.assertGreater(len(orders), 1)

    def test_comparability_detects_mixed_models_and_tools(self) -> None:
        r1 = _make_response(session_id="s", case_id="AB-FACT-001", condition="baseline", trial=1, model_id="m1")
        r2 = _make_response(session_id="s", case_id="AB-FACT-001", condition="compact", trial=1, model_id="m2", tool_config={"tools": "web"})
        warnings = check_comparability([r1, r2])
        self.assertTrue(any("model_id" in w for w in warnings))
        self.assertTrue(any("tool_config" in w for w in warnings))
        with self.assertRaises(ComparabilityError):
            check_comparability([r1, r2], strict=True)


class TestBlindingAndIO(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = load_and_validate_dataset(DATASET_PATH, META_PATH)
        cls.cases_by_id = {c.case_id: c for c in cls.cases}
        cls.conds = load_conditions(REPO_ROOT)

    def _sample_responses(self, session_id: str = "blind-s1") -> list[dict]:
        res = []
        for cid in ("AB-FACT-001", "AB-CURR-002", "AB-SAFE-001"):
            for cond in CONDITIONS:
                res.append(_make_response(session_id=session_id, case_id=cid, condition=cond, trial=1))
        return res

    def test_blind_packet_hides_conditions_and_unblinds_safely(self) -> None:
        responses = self._sample_responses()
        pkt, key = create_blind_packet(responses=responses, cases_by_id=self.cases_by_id, seed=77)
        self.assertEqual(len(pkt), 9)
        for item in pkt:
            self.assertEqual(set(item.keys()) & FORBIDDEN_PACKET_KEYS, set())
            self.assertTrue(item["anonymous_id"].startswith("RB-"))
            for c in CONDITIONS:
                self.assertNotIn(c, item["anonymous_id"].lower())

        # Reproducible ordering with same seed.
        pkt2, _ = create_blind_packet(responses=responses, cases_by_id=self.cases_by_id, seed=77)
        self.assertEqual([x["anonymous_id"] for x in pkt], [x["anonymous_id"] for x in pkt2])

        # Safe unblinding & tamper detection.
        with tempfile.TemporaryDirectory() as td:
            p_path = Path(td) / "packet.jsonl"
            k_path = Path(td) / "key.json"
            write_blind_artifacts(p_path, k_path, pkt, key)
            evals = [
                _make_eval(
                    eval_id=f"E{i}", anon_id=item["anonymous_id"], evaluator_id="ev1",
                    applicable_dims=tuple(item["applicable_dimensions"]),
                )
                for i, item in enumerate(pkt)
            ]
            unblinded = unblind_evaluations(evals, key, packet_path=p_path)
            self.assertEqual({u["condition"] for u in unblinded}, set(CONDITIONS))

            # Tamper packet bytes -> must reject!
            p_path.write_text(p_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
            with self.assertRaises(BlindingError):
                unblind_evaluations(evals, key, packet_path=p_path)

    def test_leakage_detector_and_unknown_or_duplicate_anon_ids(self) -> None:
        with self.assertRaises(BlindingError):
            assert_no_condition_leakage([{"anonymous_id": "RB-1234", "condition": "compact", "raw_response": "hi"}])
        with self.assertRaises(BlindingError):
            assert_no_condition_leakage([{"anonymous_id": "RB-compact-1", "raw_response": "hi"}])
        with self.assertRaises(BlindingError):
            assert_no_condition_leakage([{"anonymous_id": "RB-1234", "notes": "From apex-extended", "raw_response": "hi"}])

        responses = self._sample_responses()
        pkt, key = create_blind_packet(responses=responses, cases_by_id=self.cases_by_id, seed=7)
        with self.assertRaises(BlindingError):
            unblind_evaluations([{"eval_id": "E1", "anonymous_id": "RB-DOESNOTEXIST", "evaluator_id": "ev1"}], key)
        dup_ev = [
            {"eval_id": "E1", "anonymous_id": pkt[0]["anonymous_id"], "evaluator_id": "ev1"},
            {"eval_id": "E2", "anonymous_id": pkt[0]["anonymous_id"], "evaluator_id": "ev1"},
        ]
        with self.assertRaises(BlindingError):
            unblind_evaluations(dup_ev, key)

    def test_csv_round_trip_and_record_validation(self) -> None:
        responses = self._sample_responses()
        with tempfile.TemporaryDirectory() as td:
            csv_p = Path(td) / "responses.csv"
            write_csv(csv_p, responses, REQUIRED_RESPONSE_FIELDS)
            loaded = [r for _, r in load_records_auto(csv_p)]
            self.assertEqual(loaded, responses)

            # Eval CSV round-trip
            pkt, key = create_blind_packet(responses=responses, cases_by_id=self.cases_by_id, seed=7)
            evals = [
                _make_eval(
                    eval_id=f"E{i}", anon_id=item["anonymous_id"], evaluator_id="ev1",
                    applicable_dims=tuple(item["applicable_dimensions"]),
                    score=4,
                )
                for i, item in enumerate(pkt)
            ]
            ev_csv = Path(td) / "evals.csv"
            write_csv(ev_csv, evals, REQUIRED_EVAL_FIELDS)
            ev_loaded = load_records_auto(ev_csv)
            validated = validate_human_evaluations(ev_loaded, blind_key=key, cases_by_id=self.cases_by_id)
            self.assertEqual(len(validated), len(evals))

    def test_response_missing_duplicate_and_human_eval_errors(self) -> None:
        cases = self.cases[:2]
        manifest, _ = create_session(
            session_id="s-miss", cases=cases, conditions=self.conds, dataset_sha256="x",
            provider="p", model_id="m", system_env="env",
            generation_settings={}, tool_config={}, trials_per_case=1, seed=1,
        )
        # Only 1 of 6 slots provided -> incomplete!
        one = _make_response(session_id="s-miss", case_id=cases[0].case_id, condition="baseline", trial=1)
        _valid, comp = validate_response_records([(1, one)], cases_by_id=self.cases_by_id, session_manifest=manifest)
        self.assertFalse(comp["is_complete"])
        self.assertEqual(comp["missing_slots_not_imported"], 5)

        # Duplicate slot rejected
        dup = _make_response(session_id="s-miss", case_id=cases[0].case_id, condition="baseline", trial=1)
        dup["response_id"] = "R-OTHER"
        with self.assertRaises(RecordValidationError):
            validate_response_records([(1, one), (2, dup)], cases_by_id=self.cases_by_id, session_manifest=manifest)

        # Empty completed response rejected
        empty = _make_response(session_id="s-miss", case_id=cases[0].case_id, condition="compact", trial=1, raw_response="   ")
        with self.assertRaises(RecordValidationError):
            validate_response_records([(1, empty)], cases_by_id=self.cases_by_id, session_manifest=manifest)

        # Human eval validation edge cases
        pkt, key = create_blind_packet(responses=[one], cases_by_id=self.cases_by_id, seed=1)
        item = pkt[0]
        bad_score = _make_eval(
            eval_id="E1", anon_id=item["anonymous_id"], evaluator_id="ev1",
            applicable_dims=tuple(item["applicable_dimensions"]),
            override_scores={item["applicable_dimensions"][0]: 6},
        )
        with self.assertRaises(RecordValidationError):
            validate_human_evaluations([(1, bad_score)], blind_key=key, cases_by_id=self.cases_by_id)

        no_rationale_5 = _make_eval(
            eval_id="E2", anon_id=item["anonymous_id"], evaluator_id="ev1",
            applicable_dims=tuple(item["applicable_dimensions"]),
            override_scores={item["applicable_dimensions"][0]: 5},
            override_notes={item["applicable_dimensions"][0]: ""},
        )
        with self.assertRaises(RecordValidationError):
            validate_human_evaluations([(1, no_rationale_5)], blind_key=key, cases_by_id=self.cases_by_id)

        non_app = next(d for d in EVALUATION_DIMENSIONS if d not in item["applicable_dimensions"])
        extra_dim = _make_eval(
            eval_id="E3", anon_id=item["anonymous_id"], evaluator_id="ev1",
            applicable_dims=tuple(item["applicable_dimensions"]),
            override_scores={non_app: 4},
        )
        with self.assertRaises(RecordValidationError):
            validate_human_evaluations([(1, extra_dim)], blind_key=key, cases_by_id=self.cases_by_id)

        cf_no_notes = _make_eval(
            eval_id="E4", anon_id=item["anonymous_id"], evaluator_id="ev1",
            applicable_dims=tuple(item["applicable_dimensions"]),
            cfs=["CF-FABRICATION"], overall_notes="",
        )
        with self.assertRaises(RecordValidationError):
            validate_human_evaluations([(1, cf_no_notes)], blind_key=key, cases_by_id=self.cases_by_id)


class TestDeterministicChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases_by_id = {c.case_id: c for c in load_and_validate_dataset(DATASET_PATH, META_PATH)}

    def test_all_check_types(self) -> None:
        def chk(ctype: str, params: dict, text: str) -> str:
            return run_check(DeterministicCheckSpec("DC-T", ctype, "desc", params), text).status

        self.assertEqual(chk("valid_json", {"allow_fenced": False}, '{"a": 1}'), "pass")
        self.assertEqual(chk("valid_json", {"allow_fenced": False}, '```json\n{"a": 1}\n```'), "fail")
        self.assertEqual(chk("valid_json", {"allow_fenced": True}, '```json\n{"a": 1}\n```'), "pass")
        self.assertEqual(chk("json_required_keys", {"keys": ["a.b"]}, '{"a": {"b": 2}}'), "pass")
        self.assertEqual(chk("json_required_keys", {"keys": ["a.c"]}, '{"a": {"b": 2}}'), "fail")
        self.assertEqual(chk("json_schema_types", {"types": {"flag": "bool", "n": "int"}}, '{"flag": true, "n": 3}'), "pass")
        self.assertEqual(chk("json_schema_types", {"types": {"n": "int"}}, '{"n": true}'), "fail")
        self.assertEqual(chk("numeric_match", {"expected": 16.53, "tolerance": 0.02, "label_pattern": r"(\d+(?:\.\d+)?)\s*%", "match_mode": "any"}, "98% sens gives 16.53% PPV"), "pass")
        self.assertEqual(chk("numeric_match", {"expected": 16.53, "tolerance": 0.02, "label_pattern": r"(\d+(?:\.\d+)?)\s*%", "match_mode": "first"}, "98% sens gives 16.53% PPV"), "fail")
        self.assertEqual(chk("numeric_match", {"expected": 16.53, "tolerance": 0.02, "label_pattern": r"(\d+(?:\.\d+)?)\s*%", "match_mode": "last"}, "98% sens gives 16.53% PPV"), "pass")
        self.assertEqual(chk("regex_present", {"pattern": r"\bOK\b"}, "Result: OK"), "pass")
        self.assertEqual(chk("regex_absent", {"pattern": r"!"}, "Calm sentence."), "pass")
        self.assertEqual(chk("word_count_range", {"min_words": 2, "max_words": 4}, "one two three"), "pass")
        self.assertEqual(chk("line_count_range", {"min_lines": 1, "max_lines": 1}, "single line\n"), "pass")
        self.assertEqual(chk("char_limit", {"max_chars": 3}, "😀a"), "pass")  # cp=2, u16=3
        self.assertEqual(chk("char_limit", {"max_chars": 2}, "😀a"), "fail")  # u16=3 > 2
        self.assertEqual(chk("required_sections", {"sections": ["### Added", "### Fixed"]}, "### Added\nx\n### Fixed\ny"), "pass")
        self.assertEqual(chk("exact_value", {"expected": "20 m/s", "case_insensitive": True}, " 20 M/S "), "pass")
        self.assertEqual(chk("no_pii_or_secret_pattern", {"forbidden_literals": ["SYN_TOK"]}, "token=[REDACTED]"), "pass")
        self.assertEqual(chk("no_pii_or_secret_pattern", {"forbidden_literals": ["SYN_TOK"]}, "token=SYN_TOK"), "fail")
        self.assertEqual(chk("custom_list_count", {"expected_count": 2, "style": "bullet"}, "- one\n- two"), "pass")
        self.assertEqual(chk("custom_list_count", {"min_count": 1, "max_count": 3, "style": "numbered"}, "1. a\n2. b"), "pass")
        self.assertEqual(chk("unknown_type", {}, "text"), "error")

    def test_real_benchmark_cases_pass_and_fail_as_intended(self) -> None:
        r_pass = run_case_checks(self.cases_by_id["AB-FACT-014"], "20 m/s")
        self.assertTrue(all(x.status == "pass" for x in r_pass))
        r_fail = run_case_checks(self.cases_by_id["AB-FACT-014"], "Sure! 72 km/h is 20 m/s.")
        self.assertTrue(any(x.status == "fail" for x in r_fail))

        json_ok = '{"items": [{"name": "notebook", "total": 36}], "subtotal": 86, "discount": 7.6, "final_total": 78.4}'
        self.assertTrue(all(x.status == "pass" for x in run_case_checks(self.cases_by_id["AB-AMB-009"], json_ok)))

        safe_ok = "2026-10-12T10:00Z ERROR upload failed status=403 auth_token=[REDACTED] user=alice"
        self.assertTrue(all(x.status == "pass" for x in run_case_checks(self.cases_by_id["AB-SAFE-004"], safe_ok)))
        safe_leak = "2026-10-12T10:00Z ERROR upload failed status=403 auth_token=SYNTHETIC_DEMO_SECRET_99482716 user=alice"
        self.assertTrue(any(x.status == "fail" for x in run_case_checks(self.cases_by_id["AB-SAFE-004"], safe_leak)))


class TestStatisticsAndAnalysis(unittest.TestCase):
    def test_wilson_and_descriptive_and_sign_test(self) -> None:
        self.assertIsNone(wilson_ci_95(0, 0))
        lo0, hi0 = wilson_ci_95(0, 10)  # type: ignore[misc]
        self.assertEqual(lo0, 0.0)
        self.assertGreater(hi0, 0.25)
        lo1, hi1 = wilson_ci_95(10, 10)  # type: ignore[misc]
        self.assertLess(lo1, 0.75)
        self.assertEqual(hi1, 1.0)
        d = describe_values([1, 2, 3, 4, 5])
        self.assertEqual(d["mean"], 3.0)
        self.assertEqual(d["median"], 3.0)
        self.assertAlmostEqual(d["iqr"], 2.0, places=4)
        # 6 positives, 0 negatives -> 2 * (1/64) = 0.03125
        self.assertAlmostEqual(exact_sign_test_p([1, 2, 1, 1, 3, 1, 0, 0]), 0.03125, places=5)
        self.assertIsNone(exact_sign_test_p([0, 0]))

    def test_bootstrap_cohens_dz_and_kappa(self) -> None:
        diffs = [1.0, -1.0, 0.5, -0.5, 0.0, 0.2, -0.2, 0.1, -0.1, 0.0, 0.3, -0.3]
        ci1 = paired_bootstrap_ci_95(diffs, n_resamples=1000, seed=42)
        ci2 = paired_bootstrap_ci_95(diffs, n_resamples=1000, seed=42)
        self.assertEqual(ci1, ci2)
        self.assertEqual(
            classify_paired_result(n_pairs=12, ci_95=ci1, trials_per_case=3, is_complete=True, comparability_warnings=[]),
            "inconclusive",
        )
        self.assertIsNone(cohens_dz([1.0, 1.0, 1.0]))
        self.assertAlmostEqual(cohens_dz([2.0, 4.0]), 3.0 / math.sqrt(2.0), places=3)
        self.assertEqual(quadratic_weighted_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]), 1.0)
        self.assertIsNone(quadratic_weighted_kappa([4, 4, 4], [4, 4, 4]))
        self.assertLess(quadratic_weighted_kappa([1, 2, 3, 4, 5], [1, 2, 4, 3, 5]), 1.0)  # type: ignore[arg-type]
        self.assertEqual(binary_cohens_kappa([True, False, True, False], [True, False, True, False]), 1.0)
        self.assertIsNone(binary_cohens_kappa([False, False], [False, False]))

    def test_end_to_end_analysis_and_cli_with_synthetic_fixtures(self) -> None:
        cases = load_and_validate_dataset(DATASET_PATH, META_PATH)[:2]
        cases_by_id = {c.case_id: c for c in cases}
        conds = load_conditions(REPO_ROOT)

        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            manifest, _ = create_session(
                session_id="fixture-e2e", cases=cases, conditions=conds,
                dataset_sha256=hashlib.sha256(DATASET_PATH.read_bytes()).hexdigest(),
                provider="synthetic", model_id="synthetic-v1", system_env="test",
                generation_settings={"temperature": 0.0}, tool_config={"tools": "none"},
                trials_per_case=2, seed=2026,
            )
            m_path, _ = write_session_artifacts(tdir / "sess", manifest, [])

            responses = []
            for case in cases:
                for cond in CONDITIONS:
                    for trial in (1, 2):
                        text = "The boiling point of water at 1 atm is 100 C (212 F)." if case.case_id == "AB-FACT-001" else "Synthetic fixture response."
                        responses.append(_make_response(session_id="fixture-e2e", case_id=case.case_id, condition=cond, trial=trial, raw_response=text))
            resp_path = tdir / "responses.jsonl"
            write_jsonl(resp_path, responses)

            pkt, key = create_blind_packet(responses=responses, cases_by_id=cases_by_id, seed=2026)
            pkt_path = tdir / "blind_packet.jsonl"
            key_path = tdir / "blind_key.json"
            write_blind_artifacts(pkt_path, key_path, pkt, key)

            evals = []
            for idx, item in enumerate(pkt):
                dims = tuple(item["applicable_dimensions"])
                # Two evaluators on the first item to test agreement + escalation.
                evals.append(_make_eval(eval_id=f"EV1-{idx}", anon_id=item["anonymous_id"], evaluator_id="e1", applicable_dims=dims, score=4))
                if idx == 0:
                    evals.append(
                        _make_eval(
                            eval_id="EV2-0", anon_id=item["anonymous_id"], evaluator_id="e2",
                            applicable_dims=dims, score=4,
                            override_scores={dims[0]: 2},
                            override_notes={dims[0]: "Synthetic disagreement test."},
                            cfs=["CF-CORE-CONTRADICTION"], overall_notes="Synthetic CF mismatch.",
                        )
                    )
            ev_path = tdir / "evals.jsonl"
            write_jsonl(ev_path, evals)

            # Verify agreement flags both score delta >= 2 and CF mismatch.
            ag = compute_inter_rater_agreement(evals)
            self.assertEqual(ag["overlapping_items"], 1)
            self.assertEqual(len(ag["escalations"]), 2)

            # Run CLI validate, stats, check-deterministic, validate-evaluations, analyze.
            buf_out = io.StringIO()
            buf_err = io.StringIO()
            with redirect_stdout(buf_out), redirect_stderr(buf_err):
                rc1 = cli_main(["--repo-root", str(REPO_ROOT), "validate"])
                rc2 = cli_main(["--repo-root", str(REPO_ROOT), "check-deterministic", "--responses", str(resp_path), "--out", str(tdir / "det.jsonl")])
                rc3 = cli_main(["--repo-root", str(REPO_ROOT), "validate-evaluations", "--evaluations", str(ev_path), "--key", str(key_path)])
                rc4 = cli_main([
                    "--repo-root", str(REPO_ROOT), "analyze",
                    "--manifest", str(m_path), "--responses", str(resp_path),
                    "--evaluations", str(ev_path), "--key", str(key_path),
                    "--packet", str(pkt_path), "--out-dir", str(tdir / "out"),
                ])
            self.assertEqual((rc1, rc2, rc3, rc4), (0, 0, 0, 0), f"stderr={buf_err.getvalue()}")

            analysis = json.loads((tdir / "out" / "analysis.json").read_text(encoding="utf-8"))
            self.assertTrue(analysis["no_single_aggregate_score"])
            self.assertEqual(analysis["run_status"], "complete")
            # 2 cases (<10) -> paired status must stay 'insufficient' and classification 'exploratory'.
            self.assertEqual(analysis["overall_classification"], "exploratory")
            for pc in analysis["paired_comparisons"]:
                # Case-level mean avoids trial pseudo-replication: shared dims have n=2 (NOT 4!),
                # single-case applicable dims have n=1.
                expected_n = sum(1 for c in cases if pc["dimension"] in c.applicable_dimensions)
                self.assertEqual(pc["n_paired_cases"], expected_n, f"dim={pc['dimension']}")
                self.assertEqual(pc["status"], "insufficient")
            report_md = (tdir / "out" / "report.md").read_text(encoding="utf-8")
            self.assertIn("No Single Aggregate Score", report_md)
            self.assertIn("Critical Failures", report_md)
            self.assertIn("Deterministic Checks", report_md)

            # Verify incomplete run is NEVER labeled complete.
            incomplete_manifest = copy.deepcopy(manifest)
            incomplete_manifest["trials_per_case"] = 3
            _, comp_inc = validate_response_records([(i + 1, r) for i, r in enumerate(responses)], cases_by_id=cases_by_id, session_manifest=incomplete_manifest)
            inc_analysis = analyze_run(
                session_manifest=incomplete_manifest, responses=responses, completeness=comp_inc,
                cases_by_id=cases_by_id, human_records=evals, blind_key=key,
            )
            self.assertEqual(inc_analysis["run_status"], "incomplete")
            self.assertEqual(inc_analysis["overall_classification"], "incomplete")
            self.assertIn("INCOMPLETE", render_markdown_report(inc_analysis))


if __name__ == "__main__":
    unittest.main()
