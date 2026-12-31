"""Command-line interface for offline APEX-Bench v1 validation and evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from .analysis import analyze_run, write_analysis_outputs
from .blinding import create_blind_packet, write_blind_artifacts
from .conditions import check_comparability, load_conditions
from .deterministic import run_case_checks
from .io_utils import (
    load_records_auto,
    validate_human_evaluations,
    validate_response_records,
    write_csv,
    write_jsonl,
)
from .models import (
    CONDITIONS,
    REQUIRED_EVAL_FIELDS,
    REQUIRED_RESPONSE_FIELDS,
    ApexBenchError,
)
from .schema import (
    dataset_summary,
    load_and_validate_dataset,
    load_and_validate_rubric,
)
from .session import create_session, load_session_manifest, write_session_artifacts


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def _load_core_assets(repo_root: Path):
    ds_path = repo_root / "evaluation" / "datasets" / "apex-bench-v1.jsonl"
    meta_path = repo_root / "evaluation" / "datasets" / "apex-bench-v1.metadata.json"
    rubric_path = repo_root / "evaluation" / "rubrics" / "apex-bench-v1.json"
    cases = load_and_validate_dataset(ds_path, meta_path)
    rubric = load_and_validate_rubric(rubric_path)
    conditions = load_conditions(repo_root)
    ds_sha = hashlib.sha256(ds_path.read_bytes()).hexdigest()
    return cases, rubric, conditions, ds_sha


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apex_bench_cli.py",
        description="Offline APEX-Bench v1 validation, blinding, deterministic check, and analysis runner.",
    )
    parser.add_argument("--repo-root", type=Path, default=_default_repo_root(), help="Path to APEX repository root.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("validate", help="Validate dataset, manifest hash, rubric, and condition payload hashes.")
    sub.add_parser("stats", help="Print descriptive summary counts for APEX-Bench v1.")

    p_sess = sub.add_parser("init-session", help="Create a reproducible evaluation session manifest and schedule.")
    p_sess.add_argument("--session-id", required=True)
    p_sess.add_argument("--provider", required=True)
    p_sess.add_argument("--model-id", required=True)
    p_sess.add_argument("--system-env", required=True)
    p_sess.add_argument("--trials", type=int, default=3)
    p_sess.add_argument("--seed", type=int, default=20261225)
    p_sess.add_argument("--conditions", nargs="+", default=list(CONDITIONS), choices=list(CONDITIONS))
    p_sess.add_argument("--case-ids", nargs="*", default=None, help="Optional subset of case IDs.")
    p_sess.add_argument("--generation-settings", default="{}", help="JSON object describing sampling settings.")
    p_sess.add_argument("--tool-config", default="{}", help="JSON object describing tool availability.")
    p_sess.add_argument("--notes", default="")
    p_sess.add_argument("--out-dir", type=Path, required=True)

    p_vr = sub.add_parser("validate-responses", help="Validate imported response JSONL/CSV against manifest.")
    p_vr.add_argument("--responses", type=Path, required=True)
    p_vr.add_argument("--manifest", type=Path, required=True)
    p_vr.add_argument("--strict-comparability", action="store_true")

    p_det = sub.add_parser("check-deterministic", help="Run offline deterministic checks on validated responses.")
    p_det.add_argument("--responses", type=Path, required=True)
    p_det.add_argument("--out", type=Path, required=True)

    p_bl = sub.add_parser("make-blind", help="Create separated blind evaluator packet and mapping key.")
    p_bl.add_argument("--responses", type=Path, required=True)
    p_bl.add_argument("--manifest", type=Path, required=True)
    p_bl.add_argument("--packet-out", type=Path, required=True)
    p_bl.add_argument("--key-out", type=Path, required=True)
    p_bl.add_argument("--seed", type=int, default=20261225)
    p_bl.add_argument("--include-non-completed", action="store_true")

    p_ve = sub.add_parser("validate-evaluations", help="Validate blind human evaluation JSONL/CSV.")
    p_ve.add_argument("--evaluations", type=Path, required=True)
    p_ve.add_argument("--key", type=Path, required=True)

    p_an = sub.add_parser("analyze", help="Aggregate results and write analysis.json + report.md.")
    p_an.add_argument("--manifest", type=Path, required=True)
    p_an.add_argument("--responses", type=Path, required=True)
    p_an.add_argument("--evaluations", type=Path, default=None)
    p_an.add_argument("--key", type=Path, default=None)
    p_an.add_argument("--packet", type=Path, default=None)
    p_an.add_argument("--out-dir", type=Path, required=True)
    p_an.add_argument("--bootstrap-seed", type=int, default=20261225)
    p_an.add_argument("--bootstrap-resamples", type=int, default=2000)

    p_ec = sub.add_parser("export-csv", help="Convert validated JSONL records to lossless CSV.")
    p_ec.add_argument("--kind", choices=("responses", "evaluations"), required=True)
    p_ec.add_argument("--input", type=Path, required=True)
    p_ec.add_argument("--output", type=Path, required=True)

    p_ic = sub.add_parser("import-csv", help="Convert CSV records to JSONL.")
    p_ic.add_argument("--input", type=Path, required=True)
    p_ic.add_argument("--output", type=Path, required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()

    try:
        if args.command == "validate":
            cases, _rubric, conditions, ds_sha = _load_core_assets(root)
            print("APEX-BENCH VALIDATION PASSED")
            print(f"  Cases validated: {len(cases)} (sha256={ds_sha})")
            print(f"  Conditions:      {', '.join(conditions)}")
            return 0

        if args.command == "stats":
            cases, _rubric, _conditions, _sha = _load_core_assets(root)
            print(json.dumps(dataset_summary(cases), indent=2))
            return 0

        if args.command == "init-session":
            cases, _rubric, conditions, ds_sha = _load_core_assets(root)
            if args.case_ids:
                wanted = set(args.case_ids)
                cases_by_id = {c.case_id: c for c in cases}
                unknown = sorted(wanted - set(cases_by_id))
                if unknown:
                    raise ApexBenchError(f"Unknown case_id(s): {unknown}")
                selected_cases = [c for c in cases if c.case_id in wanted]
            else:
                selected_cases = cases
            gen_settings = json.loads(args.generation_settings)
            tool_cfg = json.loads(args.tool_config)
            manifest, schedule = create_session(
                session_id=args.session_id,
                cases=selected_cases,
                conditions=conditions,
                dataset_sha256=ds_sha,
                provider=args.provider,
                model_id=args.model_id,
                system_env=args.system_env,
                generation_settings=gen_settings,
                tool_config=tool_cfg,
                trials_per_case=args.trials,
                seed=args.seed,
                selected_conditions=tuple(args.conditions),
                evaluator_notes=args.notes,
            )
            m_path, s_path = write_session_artifacts(args.out_dir, manifest, schedule)
            print(f"Created session manifest: {m_path}")
            print(f"Created prompt schedule:  {s_path} ({len(schedule)} slots)")
            return 0

        if args.command == "validate-responses":
            cases, _rubric, _conditions, _sha = _load_core_assets(root)
            cases_by_id = {c.case_id: c for c in cases}
            manifest = load_session_manifest(args.manifest)
            rows = load_records_auto(args.responses)
            valid, comp = validate_response_records(rows, cases_by_id=cases_by_id, session_manifest=manifest)
            warnings = check_comparability(valid, strict=args.strict_comparability)
            print(json.dumps({"completeness": comp, "comparability_warnings": warnings}, indent=2))
            return 0

        if args.command == "check-deterministic":
            cases, _rubric, _conditions, _sha = _load_core_assets(root)
            cases_by_id = {c.case_id: c for c in cases}
            rows = load_records_auto(args.responses)
            valid, _comp = validate_response_records(rows, cases_by_id=cases_by_id)
            out_records: list[dict] = []
            for rec in valid:
                case = cases_by_id[rec["case_id"]]
                if not case.deterministic_checks or rec["status"] != "completed":
                    continue
                results = [r.to_dict() for r in run_case_checks(case, rec["raw_response"])]
                out_records.append(
                    {
                        "response_id": rec["response_id"],
                        "case_id": rec["case_id"],
                        "condition": rec["condition"],
                        "trial_number": rec["trial_number"],
                        "results": results,
                    }
                )
            write_jsonl(args.out, out_records)
            print(f"Wrote deterministic check results for {len(out_records)} response(s) to {args.out}")
            return 0

        if args.command == "make-blind":
            cases, _rubric, _conditions, _sha = _load_core_assets(root)
            cases_by_id = {c.case_id: c for c in cases}
            manifest = load_session_manifest(args.manifest)
            rows = load_records_auto(args.responses)
            valid, _comp = validate_response_records(rows, cases_by_id=cases_by_id, session_manifest=manifest)
            packet, key = create_blind_packet(
                responses=valid,
                cases_by_id=cases_by_id,
                seed=args.seed,
                include_completed_only=not args.include_non_completed,
            )
            write_blind_artifacts(args.packet_out, args.key_out, packet, key)
            print(f"Wrote blind packet ({len(packet)} items): {args.packet_out}")
            print(f"Wrote restricted mapping key: {args.key_out}")
            return 0

        if args.command == "validate-evaluations":
            cases, _rubric, _conditions, _sha = _load_core_assets(root)
            cases_by_id = {c.case_id: c for c in cases}
            blind_key = json.loads(args.key.read_text(encoding="utf-8"))
            rows = load_records_auto(args.evaluations)
            valid = validate_human_evaluations(rows, blind_key=blind_key, cases_by_id=cases_by_id)
            print(f"VALID: {len(valid)} human evaluation record(s)")
            return 0

        if args.command == "analyze":
            cases, _rubric, _conditions, _sha = _load_core_assets(root)
            cases_by_id = {c.case_id: c for c in cases}
            manifest = load_session_manifest(args.manifest)
            resp_rows = load_records_auto(args.responses)
            responses, comp = validate_response_records(resp_rows, cases_by_id=cases_by_id, session_manifest=manifest)
            human_records = None
            blind_key = None
            if args.evaluations is not None:
                if args.key is None:
                    raise ApexBenchError("--key is required when --evaluations is provided")
                blind_key = json.loads(args.key.read_text(encoding="utf-8"))
                ev_rows = load_records_auto(args.evaluations)
                human_records = validate_human_evaluations(ev_rows, blind_key=blind_key, cases_by_id=cases_by_id)
            analysis = analyze_run(
                session_manifest=manifest,
                responses=responses,
                completeness=comp,
                cases_by_id=cases_by_id,
                human_records=human_records,
                blind_key=blind_key,
                blind_packet_path=args.packet,
                bootstrap_seed=args.bootstrap_seed,
                bootstrap_resamples=args.bootstrap_resamples,
            )
            j_path, m_path = write_analysis_outputs(args.out_dir, analysis)
            print(f"Wrote analysis JSON: {j_path}")
            print(f"Wrote Markdown report: {m_path}")
            print(f"Run status: {analysis['run_status']} | Classification: {analysis['overall_classification']}")
            return 0

        if args.command == "export-csv":
            rows = load_records_auto(args.input)
            records = [r for _, r in rows]
            fields = REQUIRED_RESPONSE_FIELDS if args.kind == "responses" else REQUIRED_EVAL_FIELDS
            write_csv(args.output, records, fields)
            print(f"Exported {len(records)} row(s) to {args.output}")
            return 0

        if args.command == "import-csv":
            rows = load_records_auto(args.input)
            records = [r for _, r in rows]
            write_jsonl(args.output, records)
            print(f"Imported {len(records)} row(s) to {args.output}")
            return 0

        parser.error(f"Unknown command: {args.command}")
        return 2
    except (ApexBenchError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
