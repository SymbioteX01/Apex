# Changelog

All notable changes to **APEX — Adaptive Performance & Expert Intelligence** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and future released versions (starting from `v0.1.0`) will adhere to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Phase 0 repository foundation structure (`docs/`, `instructions/compact/`, `instructions/extended/`, `instructions/operator/`, `protocols/`, `evaluation/rubrics/`, `evaluation/datasets/`, `evaluation/baselines/`, `evaluation/reports/`, `tests/`, `scripts/`, `.github/workflows/`).
- Core documentation:
  - `docs/VISION.md` — product problem statement, mission, objectives, intended users, planned capabilities, differentiators, boundaries, and long-term direction.
  - `docs/ARCHITECTURE.md` — conceptual orchestration model, ten intelligence modules (`INTENT`, `CONTEXT`, `ROUTE`, `EXPERT`, `REASON`, `EVIDENCE`, `VERIFY`, `REFINE`, `EXECUTE`, `COMMUNICATE`), adaptive pipeline, core-to-protocol contract, planned evaluation architecture, and platform constraints.
  - `docs/DESIGN_PRINCIPLES.md` — ten engineering principles (`DP-01`–`DP-10`) and conflict-resolution hierarchy.
  - `docs/REQUIREMENTS.md` — 41 traceable requirements across `FR`, `NFR`, `REL`, `SEC`, and `TEST` categories with measurable acceptance criteria.
  - `docs/LIMITATIONS.md` — explicit limitations covering hidden reasoning, self-scoring, unavailable capabilities, tool permissions, cross-model variance, empirical evidence requirements, and prompt-injection bounds.
- Project overview and governance:
  - `README.md` with explicit Phase 0 status and unreleased installation notice.
  - `LICENSE` containing the complete Apache License 2.0 text.
  - `CONTRIBUTING.md` with contribution standards, commit conventions, and review checklist.
  - `SECURITY.md` with security/safety scope and responsible disclosure policy.
  - `ROADMAP.md` detailing the eight development phases (Phase 0 through Phase 7).
  - `.gitignore` covering Python artifacts, local environments, editor files, OS metadata, secrets, and scratch outputs.
- Offline repository validation tool:
  - `scripts/validate_repo.py` (Python standard library only) checking repository structure, relative Markdown links and anchors, requirement ID uniqueness and traceability, module/phase consistency, placeholder hygiene, and Apache 2.0 license completeness.

- Phase 1 Compact Custom Instructions package (pre-release drafts on `feat/compact-v1.1-refinement`, base of this branch):
  - `instructions/compact/SPECIFICATION.md`, `instructions/compact/apex-compact.txt` (`Compact v1.1`, 1,481 chars / 1,489 CRLF), `instructions/compact/README.md`.
  - `scripts/instruction_budget.py` and `tests/test_instruction_budget.py` (dual-metric code-point + UTF-16 budget helper and unit tests).
  - `tests/test_compact_instructions.py` (static lint checks, `R1`–`R5` clauses, and negative fixtures).
- Phase 2 Extended Intelligence Package (pre-release on `feat/extended-v1`):
  - `instructions/extended/SPECIFICATION.md` — full specification, `S0`–`S10` definitions, Compact v1.1 parity matrix, budget allocation, exclusions, and `EX-AC-01`–`EX-AC-09`.
  - `instructions/extended/apex-extended.txt` — 11-section (`S0`–`S10`), 4,270-char pure-ASCII payload (`4,281` CRLF; `730` LF reserve below 5,000; includes `S9` scoped pre-authorization rule) for Plus/Pro/Enterprise/Business/Education tiers.
  - `instructions/extended/README.md` — eligibility warning, Compact vs. Extended guide, do-not-combine notice, exact measurements, traceability, limitations, and `PENDING` manual UI record (`EX-AC-08`).
  - `scripts/instruction_lint.py` — shared stdlib static lint and invariant-parity helpers.
  - `tests/test_extended_instructions.py` — packaging, budget, `S0`–`S10` order, semantic coverage, Compact↔Extended parity, contradiction checks, and negative fixtures.
- Extended `scripts/validate_repo.py` with required Compact/Extended files, module consistency checks across Compact and Extended READMEs, and `check_extended_package` verification.
- `APEX-Bench v1` offline evaluation and benchmarking infrastructure (on `feat/apex-bench-v1`, delivering Phase 5 evaluation foundations early without modifying Compact v1.1 or Extended v1):
  - `evaluation/datasets/apex-bench-v1.schema.json`, `evaluation/datasets/apex-bench-v1.metadata.json`, and `evaluation/datasets/apex-bench-v1.jsonl` (`180` unique synthetic cases across `12` categories × `15`, `80` negative/edge/trap cases = `44.44%`, `122` deterministic checks, `SEC-005` provenance attestation).
  - `evaluation/rubrics/apex-bench-v1.json` and `evaluation/rubrics/RUBRIC.md` (8 anchored 1–5 dimensions, `N/A` handling, separate critical-failure codes, dual-reviewer disagreement adjudication, and no single aggregate score).
  - `evaluation/baselines/conditions.json` and `evaluation/baselines/README.md` (`baseline`, `compact`, `extended` condition specs with payload SHA-256 checks and comparability rules).
  - `evaluation/reports/report-template.md` (standardized empirical report template with zero fabricated numbers).
  - `scripts/apex_bench/` modular stdlib-only runner (`models.py`, `schema.py`, `conditions.py`, `deterministic.py`, `session.py`, `blinding.py`, `io_utils.py`, `stats.py`, `analysis.py`, `cli.py`) plus `scripts/apex_bench_cli.py`.
  - `docs/APEX_BENCH.md` specification and offline CLI operating guide.
  - `tests/test_apex_bench.py` comprehensive unit and end-to-end fixture tests covering schema, blinding leakage protection, deterministic checks, CSV round-trips, statistical calculations, incomplete/non-comparable reporting, and CLI workflow.
  - Extended `scripts/validate_repo.py` with `APEX-Bench v1` required files, `Implemented (APEX-Bench v1)` summary verification, and `check_apex_bench()`.

### Notes

- Operator instructions (`instructions/operator/`), the ten specialized protocols (`protocols/`), empirical benchmark runs/reports (`evaluation/reports/`), and CI workflows (`.github/workflows/`) remain planned.
- Zero live model outputs or empirical benchmark results exist yet. Manual live-UI save/reload logs (`AC-07`, `EX-AC-08`) remain `PENDING`, and no performance superiority claims are made for either Compact v1.1 or Extended v1.
