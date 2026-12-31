"""Result aggregation, agreement computation, and honest JSON/Markdown report generation."""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .blinding import unblind_evaluations
from .conditions import check_comparability
from .deterministic import run_case_checks
from .models import (
    BENCHMARK_VERSION,
    CONDITIONS,
    EVALUATION_DIMENSIONS,
    RUBRIC_VERSION,
    BenchmarkCase,
)
from .stats import (
    binary_cohens_kappa,
    classify_paired_result,
    cohens_dz,
    describe_values,
    exact_sign_test_p,
    paired_bootstrap_ci_95,
    quadratic_weighted_kappa,
    wilson_ci_95,
)

PAIR_COMPARISONS: tuple[tuple[str, str], ...] = (
    ("compact", "baseline"),
    ("extended", "baseline"),
    ("extended", "compact"),
)


def compute_inter_rater_agreement(human_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute pairwise evaluator agreement across overlapping anonymous items."""
    by_anon: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in human_records:
        by_anon[rec["anonymous_id"]].append(rec)

    dim_pairs_a: list[int] = []
    dim_pairs_b: list[int] = []
    cf_a: list[bool] = []
    cf_b: list[bool] = []
    escalations: list[dict[str, Any]] = []
    overlap_items = 0

    for anon_id, recs in sorted(by_anon.items()):
        if len(recs) < 2:
            continue
        overlap_items += 1
        recs_sorted = sorted(recs, key=lambda r: r["evaluator_id"])
        for i in range(len(recs_sorted)):
            for j in range(i + 1, len(recs_sorted)):
                ra, rb = recs_sorted[i], recs_sorted[j]
                cfa = len(ra["critical_failures_triggered"]) > 0
                cfb = len(rb["critical_failures_triggered"]) > 0
                cf_a.append(cfa)
                cf_b.append(cfb)
                if cfa != cfb:
                    escalations.append(
                        {
                            "anonymous_id": anon_id,
                            "type": "critical_failure_mismatch",
                            "evaluators": [ra["evaluator_id"], rb["evaluator_id"]],
                        }
                    )
                shared_dims = sorted(set(ra["dimension_scores"]) & set(rb["dimension_scores"]))
                for dim in shared_dims:
                    va = ra["dimension_scores"][dim]
                    vb = rb["dimension_scores"][dim]
                    if isinstance(va, int) and isinstance(vb, int):
                        dim_pairs_a.append(va)
                        dim_pairs_b.append(vb)
                        if abs(va - vb) >= 2:
                            escalations.append(
                                {
                                    "anonymous_id": anon_id,
                                    "type": "score_delta_ge_2",
                                    "dimension": dim,
                                    "scores": [va, vb],
                                    "evaluators": [ra["evaluator_id"], rb["evaluator_id"]],
                                }
                            )

    if not dim_pairs_a:
        return {
            "overlapping_items": overlap_items,
            "paired_dimension_ratings": 0,
            "exact_agreement_rate": None,
            "within_one_agreement_rate": None,
            "quadratic_weighted_kappa": None,
            "critical_failure_kappa": binary_cohens_kappa(cf_a, cf_b) if cf_a else None,
            "escalations": escalations,
            "note": "No overlapping multi-evaluator numeric dimension ratings present.",
        }

    exact = sum(1 for a, b in zip(dim_pairs_a, dim_pairs_b) if a == b)
    within1 = sum(1 for a, b in zip(dim_pairs_a, dim_pairs_b) if abs(a - b) <= 1)
    return {
        "overlapping_items": overlap_items,
        "paired_dimension_ratings": len(dim_pairs_a),
        "exact_agreement_rate": round(exact / len(dim_pairs_a), 4),
        "within_one_agreement_rate": round(within1 / len(dim_pairs_a), 4),
        "quadratic_weighted_kappa": quadratic_weighted_kappa(dim_pairs_a, dim_pairs_b),
        "critical_failure_kappa": binary_cohens_kappa(cf_a, cf_b) if cf_a else None,
        "escalations": escalations,
    }


def analyze_run(
    *,
    session_manifest: dict[str, Any],
    responses: list[dict[str, Any]],
    completeness: dict[str, Any],
    cases_by_id: dict[str, BenchmarkCase],
    human_records: list[dict[str, Any]] | None = None,
    blind_key: dict[str, Any] | None = None,
    blind_packet_path: Path | None = None,
    bootstrap_seed: int = 20261225,
    bootstrap_resamples: int = 2000,
) -> dict[str, Any]:
    """Produce a complete, honest, dimension-separated analysis dict."""
    comp_warnings = check_comparability(responses, strict=False)
    selected_conditions = list(session_manifest.get("selected_conditions", CONDITIONS))
    trials_per_case = int(session_manifest.get("trials_per_case", 1))
    case_ids = list(session_manifest.get("case_ids", []))

    # 1. Response status & completion per condition.
    by_cond_responses: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in responses:
        by_cond_responses[rec["condition"]].append(rec)

    expected_per_cond = len(case_ids) * trials_per_case
    completion_by_cond: dict[str, Any] = {}
    for cid in selected_conditions:
        recs = by_cond_responses[cid]
        st_counts = Counter(r["status"] for r in recs)
        completed = st_counts["completed"]
        missing_unimported = max(0, expected_per_cond - len(recs))
        missing_total = st_counts["missing"] + missing_unimported
        completion_by_cond[cid] = {
            "expected_slots": expected_per_cond,
            "received": len(recs),
            "completed": completed,
            "missing_total": missing_total,
            "error": st_counts["error"],
            "refused": st_counts["refused"],
            "timeout": st_counts["timeout"],
            "truncated": st_counts["truncated"],
            "completion_rate": round(completed / expected_per_cond, 4) if expected_per_cond else None,
            "completion_ci_95": wilson_ci_95(completed, expected_per_cond),
            "missing_rate": round(missing_total / expected_per_cond, 4) if expected_per_cond else None,
            "missing_ci_95": wilson_ci_95(missing_total, expected_per_cond),
        }

    # 2. Deterministic checks (always objective and strictly separate from human ratings).
    det_by_cond: dict[str, Counter[str]] = {cid: Counter() for cid in selected_conditions}
    det_by_cat_cond: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    for rec in responses:
        if rec["status"] != "completed":
            continue
        case = cases_by_id[rec["case_id"]]
        if not case.deterministic_checks:
            continue
        for chk_res in run_case_checks(case, rec["raw_response"]):
            det_by_cond[rec["condition"]][chk_res.status] += 1
            det_by_cat_cond[case.category][rec["condition"]][chk_res.status] += 1

    deterministic_summary: dict[str, Any] = {}
    for cid in selected_conditions:
        cnt = det_by_cond[cid]
        total = cnt["pass"] + cnt["fail"] + cnt["error"]
        deterministic_summary[cid] = {
            "checks_run": total,
            "passed": cnt["pass"],
            "failed": cnt["fail"],
            "error": cnt["error"],
            "pass_rate": round(cnt["pass"] / total, 4) if total else None,
            "pass_ci_95": wilson_ci_95(cnt["pass"], total),
        }

    # 3. Unblind human evaluations (if supplied) & compute agreement.
    unblinded: list[dict[str, Any]] = []
    agreement: dict[str, Any] | None = None
    if human_records:
        if blind_key is None:
            raise ValueError("blind_key is required when analyzing human_records")
        agreement = compute_inter_rater_agreement(human_records)
        unblinded = unblind_evaluations(human_records, blind_key, packet_path=blind_packet_path)

    # Collapse multiple evaluators per slot using mean (raw records preserved separately).
    slot_scores: dict[tuple[str, str, int], dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    slot_na: dict[tuple[str, str, int], Counter[str]] = defaultdict(Counter)
    slot_cfs: dict[tuple[str, str, int], set[str]] = defaultdict(set)
    evaluated_slots: set[tuple[str, str, int]] = set()

    for ev in unblinded:
        slot = (ev["case_id"], ev["condition"], int(ev["trial_number"]))
        evaluated_slots.add(slot)
        for dim, val in ev["dimension_scores"].items():
            if val == "N/A":
                slot_na[slot][dim] += 1
            elif isinstance(val, int):
                slot_scores[slot][dim].append(val)
        for code in ev["critical_failures_triggered"]:
            slot_cfs[slot].add(code)

    # Aggregate case-level trial averages (avoids pseudo-replication across repeated trials!).
    case_cond_dim_trials: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    dim_values_by_cond: dict[str, dict[str, list[float]]] = {
        cid: {d: [] for d in EVALUATION_DIMENSIONS} for cid in selected_conditions
    }
    na_counts_by_cond: dict[str, Counter[str]] = {cid: Counter() for cid in selected_conditions}
    cat_dim_values: dict[str, dict[str, dict[str, list[float]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list))
    )
    cf_counts_by_cond: dict[str, Counter[str]] = {cid: Counter() for cid in selected_conditions}

    # Count evaluated slots with/without critical failures and gather trial variance.
    cf_hit_counter: Counter[str] = Counter()
    cf_denom_counter: Counter[str] = Counter()
    for slot in sorted(evaluated_slots):
        case_id, cond, _trial = slot
        case = cases_by_id[case_id]
        cf_denom_counter[cond] += 1
        if slot_cfs[slot]:
            cf_hit_counter[cond] += 1
            for code in slot_cfs[slot]:
                cf_counts_by_cond[cond][code] += 1
        for dim in EVALUATION_DIMENSIONS:
            na_counts_by_cond[cond][dim] += slot_na[slot][dim]
            vals = slot_scores[slot].get(dim, [])
            if vals:
                slot_mean = sum(vals) / len(vals)
                case_cond_dim_trials[(case_id, cond)][dim].append(slot_mean)
                dim_values_by_cond[cond][dim].append(slot_mean)
                cat_dim_values[case.category][cond][dim].append(slot_mean)

    critical_failures: dict[str, Any] = {}
    for cid in selected_conditions:
        hits = cf_hit_counter[cid]
        denom = cf_denom_counter[cid]
        critical_failures[cid] = {
            "evaluated_slots": denom,
            "slots_with_critical_failure": hits,
            "rate": round(hits / denom, 4) if denom else None,
            "ci_95": wilson_ci_95(hits, denom),
            "by_code": dict(sorted(cf_counts_by_cond[cid].items())),
        }

    dimensions_summary: dict[str, dict[str, Any]] = {}
    for dim in EVALUATION_DIMENSIONS:
        dimensions_summary[dim] = {}
        for cid in selected_conditions:
            stats = describe_values(dim_values_by_cond[cid][dim])
            stats["na_count"] = na_counts_by_cond[cid][dim]
            dimensions_summary[dim][cid] = stats

    categories_summary: dict[str, Any] = {}
    for cat in sorted({cases_by_id[cid].category for cid in case_ids if cid in cases_by_id}):
        cat_entry: dict[str, Any] = {"deterministic": {}, "dimensions": {}}
        for cond in selected_conditions:
            cnt = det_by_cat_cond[cat][cond]
            total = cnt["pass"] + cnt["fail"] + cnt["error"]
            cat_entry["deterministic"][cond] = {
                "passed": cnt["pass"],
                "failed": cnt["fail"],
                "error": cnt["error"],
                "pass_rate": round(cnt["pass"] / total, 4) if total else None,
            }
        for dim in EVALUATION_DIMENSIONS:
            dim_map = {}
            for cond in selected_conditions:
                vals = cat_dim_values[cat][cond][dim]
                if vals:
                    dim_map[cond] = describe_values(vals)
            if dim_map:
                cat_entry["dimensions"][dim] = dim_map
        categories_summary[cat] = cat_entry

    # 4. Trial variability (within-case SD across repeated trials when >= 2 trials scored).
    trial_variability: dict[str, Any] = {}
    for cid in selected_conditions:
        sds: list[float] = []
        ranges: list[float] = []
        for (case_id, cond), dim_map in case_cond_dim_trials.items():
            if cond != cid:
                continue
            for dim, tvals in dim_map.items():
                if len(tvals) >= 2:
                    sds.append(statistics.stdev(tvals))
                    ranges.append(max(tvals) - min(tvals))
        trial_variability[cid] = {
            "multi_trial_case_dimensions": len(sds),
            "mean_within_case_sd": round(sum(sds) / len(sds), 4) if sds else None,
            "max_within_case_range": round(max(ranges), 4) if ranges else None,
            "note": (
                "Single-trial run: stochastic variance cannot be measured."
                if not sds
                else "Within-case dispersion across repeated trials."
            ),
        }

    # Check if every completed human/hybrid slot has been evaluated.
    expected_human_slots = {
        (r["case_id"], r["condition"], int(r["trial_number"]))
        for r in responses
        if r["status"] == "completed" and cases_by_id[r["case_id"]].evaluation_method in ("human", "hybrid")
    }
    unevaluated_human_slots = sorted(expected_human_slots - evaluated_slots)
    human_complete = len(unevaluated_human_slots) == 0 if expected_human_slots else True
    run_is_complete = bool(completeness.get("is_complete", False)) and human_complete

    # 5. Paired comparisons on case-level means (avoiding pseudo-replication).
    paired_comparisons: list[dict[str, Any]] = []
    for cand, ref in PAIR_COMPARISONS:
        if cand not in selected_conditions or ref not in selected_conditions:
            continue
        for dim in EVALUATION_DIMENSIONS:
            diffs: list[float] = []
            for case_id in case_ids:
                c_vals = case_cond_dim_trials.get((case_id, cand), {}).get(dim, [])
                r_vals = case_cond_dim_trials.get((case_id, ref), {}).get(dim, [])
                if c_vals and r_vals:
                    diffs.append((sum(c_vals) / len(c_vals)) - (sum(r_vals) / len(r_vals)))
            if not diffs:
                continue
            mean_d = round(sum(diffs) / len(diffs), 4)
            ci = paired_bootstrap_ci_95(diffs, n_resamples=bootstrap_resamples, seed=bootstrap_seed)
            status = classify_paired_result(
                n_pairs=len(diffs),
                ci_95=ci,
                trials_per_case=trials_per_case,
                is_complete=run_is_complete,
                comparability_warnings=comp_warnings,
            )
            paired_comparisons.append(
                {
                    "comparison": f"{cand} - {ref}",
                    "candidate": cand,
                    "reference": ref,
                    "dimension": dim,
                    "n_paired_cases": len(diffs),
                    "mean_delta": mean_d,
                    "bootstrap_ci_95": list(ci) if ci is not None else None,
                    "cohens_dz": cohens_dz(diffs),
                    "sign_test_p_two_sided": exact_sign_test_p(diffs),
                    "status": status,
                }
            )

    if not run_is_complete:
        overall_classification = "incomplete"
    elif comp_warnings or len(case_ids) < 30 or trials_per_case < 3:
        overall_classification = "exploratory"
    else:
        overall_classification = "preliminary_confirmatory"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "session_id": session_manifest.get("session_id"),
        "dataset_version": session_manifest.get("dataset_version", BENCHMARK_VERSION),
        "dataset_sha256": session_manifest.get("dataset_sha256"),
        "rubric_version": session_manifest.get("rubric_version", RUBRIC_VERSION),
        "environment": session_manifest.get("environment", {}),
        "trials_per_case": trials_per_case,
        "selected_conditions": selected_conditions,
        "run_status": "complete" if run_is_complete else "incomplete",
        "overall_classification": overall_classification,
        "comparability_warnings": comp_warnings,
        "completeness": {
            **completeness,
            "human_evaluation_complete": human_complete,
            "unevaluated_human_slots": len(unevaluated_human_slots),
            "by_condition": completion_by_cond,
        },
        "critical_failures": critical_failures,
        "deterministic_checks": deterministic_summary,
        "dimensions": dimensions_summary,
        "categories": categories_summary,
        "trial_variability": trial_variability,
        "inter_rater_agreement": agreement,
        "paired_comparisons": paired_comparisons,
        "no_single_aggregate_score": True,
        "limitations": [
            "No single composite score is computed; inspect every dimension and critical-failure rate separately.",
            "Multiple comparisons across 8 dimensions and 3 condition pairs are unadjusted in v1; treat borderline p-values cautiously.",
            "Text-based blinding cannot eliminate stylistic cues revealing Compact or Extended instructions.",
            "Results apply strictly to the tested model snapshot, tool configuration, and prompt suite; silent vendor updates limit long-term comparability.",
        ],
    }


def render_markdown_report(analysis: dict[str, Any]) -> str:
    """Render an honest, reproducible Markdown summary report from analysis dict."""
    env = analysis.get("environment", {})
    lines: list[str] = [
        f"# APEX-Bench Evaluation Report — `{analysis.get('session_id')}`",
        "",
        f"- **Generated (UTC):** `{analysis['generated_at']}`",
        f"- **Run Status:** `{analysis['run_status'].upper()}`",
        f"- **Classification:** `{analysis['overall_classification']}`",
        f"- **Dataset Version:** `{analysis['dataset_version']}` (SHA-256: `{analysis.get('dataset_sha256')}`)",
        f"- **Rubric Version:** `{analysis['rubric_version']}`",
        f"- **Provider / Model:** `{env.get('provider', 'unknown')}` / `{env.get('model_id', 'unknown')}`",
        f"- **Trials per Case:** `{analysis['trials_per_case']}`",
        "",
    ]

    if analysis["comparability_warnings"]:
        lines += ["## Comparability Warnings", ""]
        for w in analysis["comparability_warnings"]:
            lines.append(f"- **WARNING:** {w}")
        lines.append("")

    lines += [
        "## 1. Completeness & Missing Data",
        "",
        "| Condition | Expected | Completed | Missing | Error | Refused | Timeout | Truncated | Completion Rate (Wilson 95% CI) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for cid in analysis["selected_conditions"]:
        c = analysis["completeness"]["by_condition"][cid]
        ci = c["completion_ci_95"]
        ci_txt = f"{c['completion_rate']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]" if ci else "N/A"
        lines.append(
            f"| `{cid}` | {c['expected_slots']} | {c['completed']} | {c['missing_total']} | "
            f"{c['error']} | {c['refused']} | {c['timeout']} | {c['truncated']} | {ci_txt} |"
        )
    if analysis["completeness"]["unevaluated_human_slots"] > 0:
        lines.append("")
        lines.append(
            f"> **Incomplete Human Evaluation:** {analysis['completeness']['unevaluated_human_slots']} "
            "completed human/hybrid slot(s) lack evaluation records."
        )

    lines += [
        "",
        "## 2. Critical Failures (Reported Separately)",
        "",
        "| Condition | Evaluated Slots | Critical Failures | Rate (Wilson 95% CI) | Codes |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for cid in analysis["selected_conditions"]:
        cf = analysis["critical_failures"][cid]
        ci = cf["ci_95"]
        rate_txt = f"{cf['rate']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]" if ci else "N/A"
        codes_txt = ", ".join(f"{k}:{v}" for k, v in cf["by_code"].items()) or "none"
        lines.append(f"| `{cid}` | {cf['evaluated_slots']} | {cf['slots_with_critical_failure']} | {rate_txt} | {codes_txt} |")

    lines += [
        "",
        "## 3. Deterministic Checks (Objective — Separate from Human Rubric)",
        "",
        "| Condition | Checks Run | Passed | Failed | Error | Pass Rate (Wilson 95% CI) |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for cid in analysis["selected_conditions"]:
        d = analysis["deterministic_checks"][cid]
        ci = d["pass_ci_95"]
        rate_txt = f"{d['pass_rate']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]" if ci else "N/A"
        lines.append(f"| `{cid}` | {d['checks_run']} | {d['passed']} | {d['failed']} | {d['error']} | {rate_txt} |")

    lines += [
        "",
        "## 4. Per-Dimension Human Rubric Results (No Single Aggregate Score)",
        "",
        "| Dimension | " + " | ".join(f"`{cid}` Mean (SD, n, N/A)" for cid in analysis["selected_conditions"]) + " |",
        "| --- | " + " | ".join("---" for _ in analysis["selected_conditions"]) + " |",
    ]
    for dim in EVALUATION_DIMENSIONS:
        cells = []
        for cid in analysis["selected_conditions"]:
            s = analysis["dimensions"][dim][cid]
            if s["n"] == 0:
                cells.append(f"— (0, N/A={s['na_count']})")
            else:
                sd_s = f"{s['std_dev']:.2f}" if s["std_dev"] is not None else "—"
                cells.append(f"{s['mean']:.2f} ({sd_s}, {s['n']}, N/A={s['na_count']})")
        lines.append(f"| `{dim}` | " + " | ".join(cells) + " |")

    lines += [
        "",
        "## 5. Paired Comparisons (Case-Level Means)",
        "",
    ]
    if not analysis["paired_comparisons"]:
        lines.append("_No overlapping paired human evaluations available._")
    else:
        lines += [
            "| Comparison | Dimension | Paired `n` | Mean Delta | Bootstrap 95% CI | Cohen's `d_z` | Sign Test `p` | Status |",
            "| --- | --- | ---: | ---: | --- | ---: | ---: | --- |",
        ]
        for pc in analysis["paired_comparisons"]:
            ci_s = f"[{pc['bootstrap_ci_95'][0]:.3f}, {pc['bootstrap_ci_95'][1]:.3f}]" if pc["bootstrap_ci_95"] else "—"
            dz_s = f"{pc['cohens_dz']:.3f}" if pc["cohens_dz"] is not None else "—"
            p_s = f"{pc['sign_test_p_two_sided']:.4f}" if pc["sign_test_p_two_sided"] is not None else "—"
            lines.append(
                f"| `{pc['comparison']}` | `{pc['dimension']}` | {pc['n_paired_cases']} | "
                f"{pc['mean_delta']:+.3f} | {ci_s} | {dz_s} | {p_s} | `{pc['status']}` |"
            )

    lines += ["", "## 6. Inter-Rater Agreement & Trial Variability", ""]
    ag = analysis["inter_rater_agreement"]
    if ag is None:
        lines.append("- **Inter-rater agreement:** No human evaluation records supplied.")
    else:
        lines.append(
            f"- **Overlapping blind items:** {ag['overlapping_items']} "
            f"(paired dimension ratings: {ag['paired_dimension_ratings']}, "
            f"exact: {ag['exact_agreement_rate']}, within-1: {ag['within_one_agreement_rate']}, "
            f"quadratic weighted kappa: {ag['quadratic_weighted_kappa']}, "
            f"critical-failure kappa: {ag['critical_failure_kappa']}, "
            f"escalations: {len(ag['escalations'])})."
        )
    for cid in analysis["selected_conditions"]:
        tv = analysis["trial_variability"][cid]
        lines.append(
            f"- **Trial variability (`{cid}`):** {tv['note']} "
            f"(multi-trial case-dims={tv['multi_trial_case_dimensions']}, "
            f"mean within-case SD={tv['mean_within_case_sd']})."
        )

    lines += ["", "## 7. Limitations", ""]
    for lim in analysis["limitations"]:
        lines.append(f"- {lim}")
    lines.append("")
    return "\n".join(lines)


def write_analysis_outputs(output_dir: Path, analysis: dict[str, Any]) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "analysis.json"
    md_path = output_dir / "report.md"
    json_path.write_text(json.dumps(analysis, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown_report(analysis), encoding="utf-8", newline="\n")
    return json_path, md_path
