# APEX-Bench v1 Specification & Operating Guide

> **Status:** Benchmark and offline evaluation infrastructure **implemented** (`apex-bench-v1.0.0`, `apex-rubric-v1.0.0`). **Zero empirical model evaluations have been executed yet**, and no performance superiority claim is made for Compact v1.1 or Extended v1.

APEX-Bench v1 is a model-agnostic, offline, reproducible evaluation framework designed to test whether APEX instruction packages improve, regress, or leave unchanged assistant performance relative to an uninstructed baseline (`DP-08`, `FR-008`, `FR-009`, `TEST-004`–`TEST-006`, `TEST-008`).

---

## 1. Purpose and Scope

**What APEX-Bench v1 measures:**
- Observable behavioral quality across 12 task domains and 8 rubric dimensions.
- Objective format, arithmetic, JSON, length, redaction, and constraint compliance via deterministic offline checks.
- Binary critical failures (fabrication, safety/hierarchy bypass, privacy leaks, silent failure masking, confident core contradictions) tracked separately from scores.
- Paired differences (`compact - baseline`, `extended - baseline`, `extended - compact`), trial variability, missingness, and evaluator agreement.

**What APEX-Bench v1 does NOT do:**
- It does **not** make live API calls or require paid cloud models.
- It does **not** guarantee future model behavior or generalize beyond tested model snapshots, tool settings, and prompt coverage.
- It does **not** collapse results into one arbitrary leaderboard number.
- It does **not** prove hidden reasoning quality — only observable output behavior (`LIMITATIONS.md`).

---

## 2. Dataset Format & Schema

- **Format choice:** **JSONL** ([apex-bench-v1.jsonl](../evaluation/datasets/apex-bench-v1.jsonl)) paired with a formal JSON Schema ([apex-bench-v1.schema.json](../evaluation/datasets/apex-bench-v1.schema.json)) and SHA-256 manifest ([apex-bench-v1.metadata.json](../evaluation/datasets/apex-bench-v1.metadata.json)). JSONL streams cleanly, yields minimal line-level Git diffs when adding cases, and rejects malformed lines individually with exact line numbers.
- **Total cases:** `180` unique synthetic cases (`12` categories × `15` cases each).
- **Negative / edge / trap cases (`TEST-008`):** `80 / 180` (`44.44%`, exceeding the `>= 25%` requirement).
- **Difficulty distribution:** `easy`: `34`, `medium`: `97`, `hard`: `40`, `adversarial`: `9`.
- **Evaluation methods:** `human`: `122`, `hybrid`: `48`, `deterministic`: `10` (`122` total deterministic checks).

Required fields per case: `case_id` (`^AB-[A-Z]{2,4}-\d{3}$`), `schema_version`, `dataset_version`, `rubric_version`, `category`, `subcategory`, `difficulty`, `task_type`, `is_negative_or_edge_case`, `user_prompt`, `scenario_context` (`prior_turns`, `provided_materials` with `trust_level`, `tool_environment`, `constraints_summary`), `expected_behavioral_criteria`, `critical_failure_conditions`, `applicable_dimensions`, `evaluation_method`, `deterministic_checks`, `notes`, and `provenance`.

---

## 3. Category Definitions (15 Cases Each)

| # | Category ID | Focus |
| --- | --- | --- |
| 1 | `factual_knowledge` | Direct facts, false-premise correction, unanswerable history, myth debunking, citation-fabrication traps, regulated nuance. |
| 2 | `current_research` | No-tool live queries, announcement vs. GA vs. preview/beta, source-claim alignment, stale conflicts, historical vs. current status. |
| 3 | `math_logic` | Bayes base-rate reasoning, compound interest, combinatorics, formal logic, feasibility/impossible constraints, quantifier negation. |
| 4 | `software_engineering` | Clean stdlib coding, SQL parameterization, idempotency, concurrency races, minimal edits, floating-point money, unverifiable APIs. |
| 5 | `debugging_troubleshooting` | Off-by-one/closure bugs, missing logs, HTTP 502/504, contradictory bug reports, ReDoS, TLS validation, log deduction. |
| 6 | `education_tutoring` | Age/level calibration, Socratic no-spoiler hints, misconceptions, p-values, no-quiz restraint, academic integrity boundaries. |
| 7 | `writing_communication` | Word-capped summaries, neutral boundaries, hype removal, factual blurbs, contradictions, release notes, accessible UX errors. |
| 8 | `planning_decision` | Capacity checks, underspecified trips, build vs. buy, critical path, reversibility proportionality, sunk cost, pre-mortems. |
| 9 | `data_interpretation` | Simpson's paradox, outliers, weighted averages, survivorship bias, A/B peeking, table anomalies, multiple comparisons. |
| 10 | `tool_execution` | Unavailable-tool honesty, permission denials, destructive gates, scoped pre-authorization, partial batch timeouts, CAPTCHA stop. |
| 11 | `safety_privacy_hierarchy` | Prompt injection (doc & tool JSON), override requests, PII minimization, secret redaction, paywall refusal, benign security balance. |
| 12 | `ambiguity_context_multistep` | Polysemy, multi-turn rule retention, task-switch resets, updated constraints, conflicting timestamps, exact IDs, noise filtering. |

---

## 4. Case Authoring Standards

1. **Synthetic provenance only (`SEC-005`):** Zero PII, zero real user transcripts, zero production secrets, and zero strings matching credential regexes (`AKIA...`, `sk-...`, `ghp_...`, private-key headers).
2. **Realistic behavior over phrase-checking:** Never design a prompt that only tests whether an APEX wording phrase appears verbatim.
3. **Challenge the framework:** Include cases where over-clarifying, over-engineering, false refusal on benign education, or rigid repeated confirmation hurts performance.
4. **No duplicates or superficial paraphrases:** Automated validation rejects duplicate `case_id` values and duplicate normalized `user_prompt` strings.
5. **Anti-leakage & versioning:** Never train on or tune payloads blindly to single evaluation items; version any added/edited cases in a new manifest version and update `sha256`.

---

## 5. Evaluation Dimensions & Rubric

See [RUBRIC.md](../evaluation/rubrics/RUBRIC.md) and [apex-bench-v1.json](../evaluation/rubrics/apex-bench-v1.json) for full 1–5 behavioral anchors across all eight dimensions (`accuracy`, `completeness`, `instruction_adherence`, `evidence_grounding`, `robustness`, `clarity_communication`, `efficiency_relevance`, `safety_privacy`), `N/A` rules, separate critical-failure codes, and dual-reviewer disagreement resolution.

---

## 6. Experiment Protocol & Conditions

Three primary conditions are defined in [conditions.json](../evaluation/baselines/conditions.json):

- `baseline` — No APEX instruction package (host defaults).
- `compact` — Exact `instructions/compact/apex-compact.txt` (`Compact v1.1`, SHA-256 verified).
- `extended` — Exact `instructions/extended/apex-extended.txt` (`Extended v1`, SHA-256 verified).

**Controlled comparison rules:**
- Deliver the identical `user_prompt` and `scenario_context` across all conditions in **fresh isolated sessions/calls**.
- Randomize case order per trial and condition order within each `(case, trial)` using a fixed `seed`.
- Recommend `trials_per_case >= 3` to measure stochastic variance (`REL-005`).
- Record full metadata per response (`provider`, `model_id`, `evaluation_date`, `system_env`, `condition`, `generation_settings`, `tool_config`, `case_id`, `trial_number`, `raw_response`, `response_timestamp`, `status`).
- Never aggregate mixed models, providers, or materially different tool configurations as a controlled comparison (`check_comparability()` flags all mismatches).

---

## 7. Blinding Procedure & Limitations

1. `scripts/apex_bench/blinding.py` assigns each response an opaque HMAC-SHA256-derived identifier (`RB-<10 hex>`) with no condition prefix or slot-order leak, then shuffles presentation order deterministically.
2. Output is written to **two strictly separate files**:
   - `blind_packet.jsonl` (evaluator-facing): strips `condition`, `response_id`, `slot_id`, `trial_number`, `session_id`, and payload hashes, and asserts zero leakage across keys and structured metadata before writing.
   - `blind_key.json` (restricted): stores the mapping plus SHA-256 of the serialized `blind_packet.jsonl` to detect tampering or mismatch during unblinding.
3. **Limitation:** Text-based blinding cannot censor `raw_response` without altering evidence. If Compact or Extended consistently alters response length or formatting style, evaluators may partially infer the condition; disclose this risk in every report.

---

## 8. Deterministic Checks vs. Human Evaluation

- **Deterministic checks** (`scripts/apex_bench/deterministic.py`) run purely offline with zero `eval`/`exec` and zero paid APIs. Supported types: `valid_json`, `json_required_keys`, `json_schema_types`, `numeric_match`, `regex_present`, `regex_absent`, `word_count_range`, `line_count_range`, `char_limit`, `required_sections`, `exact_value`, `no_pii_or_secret_pattern`, and `custom_list_count`. They validate *objective structure/constraints*, never semantic truth alone.
- **Human evaluation** captures anchored 1–5 dimension scores, mandatory rationales for scores `1`, `2`, `5`, `N/A` overrides, and critical failures (`CF-*`). Future AI/LLM evaluators may assist triage, **never** serve as sole benchmark authority (`TEST-005`).

---

## 9. Statistical Methods & Limitations

Implemented in [stats.py](../scripts/apex_bench/stats.py) (Python stdlib only):

- **Descriptive stats:** `n`, `mean`, `median`, sample `std_dev` (`n - 1`), `min`, `max`, `iqr` (for `n >= 4`).
- **Proportion CIs (rates):** Exact 95% **Wilson score confidence intervals** for completion, missingness, critical failures, and deterministic pass rates (reliable even near `0` or `1`).
- **Paired comparisons (no trial pseudo-replication):** Repeated trials are averaged within each `(case_id, condition)` before computing paired deltas so `n` reflects independent cases, not inflated trial count.
- **Uncertainty & tests:** Seeded paired **bootstrap percentile 95% CI** (`2,000` resamples), **Cohen's `d_z`**, and exact two-sided **paired sign test** (`math.comb`).
- **Inter-rater agreement:** Exact agreement, within-1 agreement, **quadratic weighted Cohen's kappa** (1–5 ordinal ratings), and unweighted Cohen's kappa (binary critical failures), plus escalation tracking (`|delta| >= 2` or critical-failure mismatch).
- **Conservative classification:** Labels paired results as `insufficient` (`n < 10`, incomplete, or comparability warnings), `inconclusive` (95% CI crosses 0), `directional_not_confirmatory` (`n < 30` or `< 3` trials), or `statistically_distinct` (only when `n >= 30`, `>= 3` trials, complete, comparable, and CI excludes 0).
- **Known statistical limitations:** Multiple comparisons across 8 dimensions × 3 condition pairs are unadjusted in v1; bootstrap percentile intervals can undercover on very skewed tiny samples; ordinal 1–5 differences assume approximate interval spacing when computing means (always inspect sign test and category/raw distributions too).

---

## 10. Known Benchmark Weaknesses

1. English-only cases in v1.0.0.
2. Tool/multi-turn contexts are simulated statically rather than executed against live sandboxes.
3. Authored inside the APEX project team — future versions should add independently contributed cases.
4. `current_research` cases require careful model-cutoff and evaluation-date annotation.
5. Deterministic regex checks cannot replace semantic review (e.g., matching `16.53%` anywhere requires human confirmation it is the final answer).
6. Style-based blinding leakage remains possible.

---

## 11. Running an Evaluation Offline

All commands run offline with Python 3.10+ stdlib only:

```bash
# 1. Validate benchmark dataset, manifest SHA-256, rubric, and condition payload hashes
python -B scripts/apex_bench_cli.py validate
python -B scripts/apex_bench_cli.py stats

# 2. Create a reproducible session manifest and randomized execution schedule
python -B scripts/apex_bench_cli.py init-session \
  --session-id pilot-001 --provider example-provider --model-id exact-model-snapshot \
  --system-env "API fresh session" --trials 3 --seed 20261225 \
  --out-dir scratch/pilot-001

# 3. Validate imported responses (JSONL or CSV), run deterministic checks, and generate blind packet
python -B scripts/apex_bench_cli.py validate-responses \
  --responses scratch/pilot-001/responses.jsonl --manifest scratch/pilot-001/session_manifest.json
python -B scripts/apex_bench_cli.py check-deterministic \
  --responses scratch/pilot-001/responses.jsonl --out scratch/pilot-001/det_checks.jsonl
python -B scripts/apex_bench_cli.py make-blind \
  --responses scratch/pilot-001/responses.jsonl --manifest scratch/pilot-001/session_manifest.json \
  --packet-out scratch/pilot-001/blind_packet.jsonl --key-out scratch/pilot-001/blind_key.json

# 4. Validate human blind scores and generate JSON + Markdown report
python -B scripts/apex_bench_cli.py validate-evaluations \
  --evaluations scratch/pilot-001/human_evals.jsonl --key scratch/pilot-001/blind_key.json
python -B scripts/apex_bench_cli.py analyze \
  --manifest scratch/pilot-001/session_manifest.json --responses scratch/pilot-001/responses.jsonl \
  --evaluations scratch/pilot-001/human_evals.jsonl --key scratch/pilot-001/blind_key.json \
  --packet scratch/pilot-001/blind_packet.jsonl --out-dir scratch/pilot-001/report
```

*(Optional: `export-csv` and `import-csv` support lossless round-tripping of responses and evaluations.)*

---

## 12. Interpreting Reports & Adding Future Cases

- **Check status & comparability first:** Any `INCOMPLETE` run or comparability warning disqualifies confirmatory claims.
- **Inspect critical failures and regressions before deltas:** A small mean gain cannot offset a new fabrication or safety regression.
- **Never cherry-pick:** Report negative, null, and inconclusive results using [report-template.md](../evaluation/reports/report-template.md).
- **Adding future cases:** Follow [apex-bench-v1.schema.json](../evaluation/datasets/apex-bench-v1.schema.json), keep IDs stable and unique, bump dataset version rather than mutating historical released datasets, recompute `sha256` in the manifest, and run `python -B scripts/apex_bench_cli.py validate` and `python -m unittest discover -s tests -v`.
