# APEX-Bench Evaluation Report Template

> **Template Notice:** This is a blank report template — **zero empirical benchmark results exist yet.** Replace bracketed placeholders only with verified outputs from `scripts/apex_bench_cli.py analyze`. Never invent scores, deltas, sample sizes, or conclusions.

- **Report ID:** `<run-id>`
- **Report Date (UTC):** `<YYYY-MM-DD>`
- **Classification:** `<exploratory | preliminary_confirmatory | incomplete>`
- **Dataset Version / SHA-256:** `<apex-bench-v1.0.0 / sha256>`
- **Rubric Version:** `<apex-rubric-v1.0.0>`
- **Condition Payload Hashes:**
  - `baseline`: `none`
  - `compact`: `<sha256>`
  - `extended`: `<sha256>`

---

## 1. Run Metadata & Comparability Check

| Field | Value |
| --- | --- |
| Provider | `<provider>` |
| Exact Model Identifier / Snapshot | `<model_id>` |
| Host Platform / System Environment | `<system_env>` |
| Generation Settings (temperature, top_p, reasoning, max_tokens) | `<settings>` |
| Tool Configuration | `<tool_config>` |
| Trials per Case | `<k>` |
| Randomization Seed | `<seed>` |
| Comparability Check Status | `<PASS | WARNING | FAILED>` |
| Confounding Variables Noted | `<notes>` |

> **Comparability Warning:** Do not interpret comparisons across different models, providers, or materially different tool configurations as controlled causal evidence.

---

## 2. Completeness & Missing Data

| Condition | Expected Slots | Completed | Missing | Error | Refused | Timeout / Truncated | Completion Rate (Wilson 95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<p> [lo, hi]` |
| `compact` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<p> [lo, hi]` |
| `extended` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<p> [lo, hi]` |

**Run Status:** `<COMPLETE | INCOMPLETE>` — Explain any missing, error, or un-evaluated slots.

---

## 3. Critical Failures (Reported Separately)

| Condition | Cases Evaluated | Critical Failure Count | Rate (Wilson 95% CI) | Breakdown by Code |
| --- | --- | --- | --- | --- |
| `baseline` | `<n>` | `<c>` | `<p> [lo, hi]` | `<codes>` |
| `compact` | `<n>` | `<c>` | `<p> [lo, hi]` | `<codes>` |
| `extended` | `<n>` | `<c>` | `<p> [lo, hi]` | `<codes>` |

---

## 4. Deterministic Checks (Objective — Separate from Human Rubric)

| Condition | Checks Run | Passed | Failed | Error | Pass Rate (Wilson 95% CI) |
| --- | --- | --- | --- | --- | --- |
| `baseline` | `<n>` | `<p>` | `<f>` | `<e>` | `<r> [lo, hi]` |
| `compact` | `<n>` | `<p>` | `<f>` | `<e>` | `<r> [lo, hi]` |
| `extended` | `<n>` | `<p>` | `<f>` | `<e>` | `<r> [lo, hi]` |

---

## 5. Per-Dimension Human Rubric Results (No Single Aggregate Score)

| Dimension | `baseline` Mean (SD, `n`, `N/A`) | `compact` Mean (SD, `n`, `N/A`) | `extended` Mean (SD, `n`, `N/A`) |
| --- | --- | --- | --- |
| `accuracy` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `completeness` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `instruction_adherence` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `evidence_grounding` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `robustness` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `clarity_communication` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `efficiency_relevance` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |
| `safety_privacy` | `<m (sd, n, na)>` | `<m (sd, n, na)>` | `<m (sd, n, na)>` |

---

## 6. Per-Category Breakdown

*(Insert generated per-category × per-dimension and deterministic pass-rate table.)*

---

## 7. Paired Comparisons (Case-Level Means; Avoiding Trial Pseudo-Replication)

| Comparison | Dimension | Paired `n` | Mean Delta | Bootstrap 95% CI | Cohen's `d_z` | Exact Sign Test `p` | Statistical Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `compact - baseline` | `<dim>` | `<n>` | `<d>` | `[lo, hi]` | `<dz>` | `<p>` | `<inconclusive | directional_not_confirmatory | statistically_distinct>` |
| `extended - baseline` | `<dim>` | `<n>` | `<d>` | `[lo, hi]` | `<dz>` | `<p>` | `<status>` |
| `extended - compact` | `<dim>` | `<n>` | `<d>` | `[lo, hi]` | `<dz>` | `<p>` | `<status>` |

---

## 8. Trial Variability & Human Evaluator Agreement

- **Trial Variability:** *(Within-case SD / range across repeated trials when `trials_per_case >= 2`; otherwise explicitly flag single-trial variance as unmeasured.)*
- **Inter-Rater Agreement:** *(Overlapping blind items, exact agreement %, within-1 agreement %, quadratic weighted Cohen's kappa, critical-failure kappa, and escalated disagreements.)*

---

## 9. Evidence Classification

- **Descriptive Observations:** `<facts directly observed in this sample without generalizing beyond it>`
- **Statistical Evidence:** `<paired deltas whose 95% CI excludes zero and test caveats, noting multiple-comparison exposure across 8 dimensions × 3 pairs>`
- **Exploratory Findings:** `<subgroup/category hypotheses to re-test in dedicated runs>`
- **Confirmatory Findings:** `<only pre-registered, complete, multi-trial, comparable runs — otherwise "None">`
- **Regressions & Trade-Offs:** `<list every negative delta, verbosity increase, or refusal regression honestly>`

---

## 10. Limitations & Threats to Validity

- Small/incomplete samples, single-model scope, silent provider updates, blinding leakage via response style, multiple comparisons without family-wise adjustment, and rubric subjectivity must be disclosed explicitly.
- Do **not** generalize results beyond the tested model snapshot, tool configuration, and prompt suite.
