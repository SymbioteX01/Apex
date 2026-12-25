# APEX Development Roadmap

> **Status:** `APEX-Bench v1` offline evaluation infrastructure implemented on `feat/apex-bench-v1` (built ahead of Operator and Protocols; empirical runs not started). APEX follows an eight-phase plan (Phase 0 through Phase 7). No dates are fabricated; progression is gated by completion of each phase's exit criteria and empirical verification rather than arbitrary calendar targets.

## Overview

| Phase | Name | Primary Location(s) | Status | Depends On |
| --- | --- | --- | --- | --- |
| **Phase 0** | Foundation | `README.md`, `docs/`, governance, `scripts/validate_repo.py` | Completed | — |
| **Phase 1** | Compact ChatGPT Custom Instructions | `instructions/compact/`, `tests/` | Pre-release draft (`Compact v1.1`); pending `AC-07` UI log | Phase 0 |
| **Phase 2** | Extended ChatGPT Custom Instructions | `instructions/extended/`, `tests/` | Pre-release draft (`Extended v1`); pending `EX-AC-08` UI log | Phase 1 |
| **Phase 3** | Operator-Specific Instruction Package | `instructions/operator/`, `tests/` | Planned | Phases 1–2 |
| **Phase 4** | Ten Specialized Intelligence Protocols | `protocols/`, `tests/` | Planned | Phases 1–3 |
| **Phase 5** | Evaluation & Benchmarking Framework | `evaluation/rubrics/`, `evaluation/datasets/`, `evaluation/baselines/` | `APEX-Bench v1` foundation implemented early on `feat/apex-bench-v1`; empirical runs pending | Phases 0–2 *(Operator/protocol cases follow Phases 3–4)* |
| **Phase 6** | Empirical Testing, Calibration & Refinement | `evaluation/reports/`, `instructions/`, `protocols/` | Planned | Phase 5 |
| **Phase 7** | Release Readiness & Open-Source Packaging | `.github/workflows/`, release docs, tags | Planned | Phase 6 |

---

## Phase 0 — Foundation *(Completed)*

**Goal:** Establish a clean, honest, maintainable repository foundation before authoring any instruction text.

- **Deliverables:** Directory structure; `README.md`; Apache 2.0 `LICENSE`; `CONTRIBUTING.md`; `SECURITY.md`; `CHANGELOG.md`; `ROADMAP.md`; `.gitignore`; `docs/VISION.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN_PRINCIPLES.md`, `docs/LIMITATIONS.md`, `docs/REQUIREMENTS.md`; `scripts/validate_repo.py`.
- **Key Requirements:** `FR-011`, `NFR-003`, `NFR-005`–`NFR-008`, `SEC-004`, `SEC-007`, `TEST-001`, `TEST-002`.
- **Exit Criteria:** `python scripts/validate_repo.py` passes with exit code `0`; maintainer confirms repository hosting metadata (copyright owner, security contact, remote URL); no unverified claims or premature instruction files exist.

## Phase 1 — Compact ChatGPT Custom Instructions *(Pre-release Draft — Pending `AC-07`)*

**Goal:** Author the lean, high-signal compact core package suitable for strict entry-tier Custom Instruction budgets.

- **Deliverables:** Deployable compact package and usage/setup notes in `instructions/compact/`; verified character-budget specification (checked against live vendor docs); initial static linting checks in `tests/` (character count, UTF-8 cleanliness, placeholder detection).
- **Key Requirements:** `FR-001`, `FR-005`–`FR-007`, `NFR-001`, `NFR-002`, `REL-001`, `REL-006`, `SEC-001`, `SEC-002`, `SEC-006`, `TEST-003`.
- **Exit Criteria:** Package fits strictly within the verified compact budget, aligns with `DP-01`–`DP-10`, passes static tests and security review, and documents exact setup steps and tier caveats.

## Phase 2 — Extended ChatGPT Custom Instructions *(Pre-release Draft — Pending `EX-AC-08`)*

**Goal:** Author the extended core package for larger Custom Instruction tiers and custom assistant profiles without contradicting compact invariants.

- **Deliverables:** Deployable extended package and diff/alignment rationale against compact in `instructions/extended/`; updated static budget/alignment tests in `tests/`.
- **Key Requirements:** `FR-002`, `FR-005`–`FR-007`, `NFR-001`, `NFR-002`, `NFR-004`, `REL-001`, `REL-006`, `SEC-001`, `SEC-002`, `SEC-006`, `TEST-003`.
- **Exit Criteria:** Package fits strictly within the verified extended budget, introduces zero contradictions with `instructions/compact/`, and documents when to choose compact vs. extended.

## Phase 3 — Operator-Specific Instruction Package *(Planned)*

**Goal:** Author execution-focused instructions for browser- and tool-using agents operating on live external interfaces and dynamic web content.

- **Deliverables:** Deployable Operator instruction package (global and optional site-scoped guidance pattern) in `instructions/operator/`; safety and confirmation-gate review notes; static tests covering Operator invariants.
- **Key Requirements:** `FR-003`, `FR-005`–`FR-007`, `NFR-001`, `REL-001`, `REL-002`, `REL-006`, `SEC-001`–`SEC-003`, `SEC-006`, `TEST-003`.
- **Exit Criteria:** Explicit coverage of state inspection, minimal reversible actions, irreversible-action confirmation, prompt-injection defense, blocked/CAPTCHA stop-and-report behavior, and verified outcome reporting.

## Phase 4 — Ten Specialized Intelligence Protocols *(Planned)*

**Goal:** Design and author ten modular, on-demand intelligence protocols that extend core packages without bloating always-on instructions.

- **Deliverables:** Common protocol specification template and exactly ten protocol files in `protocols/`, each declaring scope, activation criteria, module mapping, compatibility with `compact/`/`extended/`/`operator/`, loading assumptions, and limits; automated protocol-schema validation in `tests/`.
- **Key Requirements:** `FR-004`, `FR-007`, `FR-012`, `NFR-002`, `NFR-004`, `REL-001`, `REL-006`, `SEC-001`, `SEC-002`, `SEC-006`, `TEST-003`.
- **Exit Criteria:** Exactly 10 protocols exist, pass schema/link/security checks, introduce no contradictions with core invariants, and explicitly document manual vs. automatic invocation behavior.

## Phase 5 — Evaluation & Benchmarking Framework *(Foundation Implemented Early: `APEX-Bench v1`)*

**Goal:** Build the reproducible, unbiased evaluation scaffold required to test APEX empirically before making any performance claims.

- **Deliverables:** Task-specific rubrics in `evaluation/rubrics/`; versioned synthetic/anonymized prompt suites in `evaluation/datasets/` (with >=25% negative, ambiguous, boundary, and over-engineering-trap cases); baseline definitions and capture templates in `evaluation/baselines/`; standardized report schema/template; lightweight evaluation validation helpers in `scripts/` and `tests/`.
- **Key Requirements:** `FR-008`, `FR-009`, `FR-010`, `REL-004`, `SEC-005`, `TEST-004`, `TEST-005`, `TEST-008`.
- **Exit Criteria:** Every dataset category maps to an explicit rubric separating deterministic checks from judge-based scores; privacy/provenance attestation exists for every dataset entry; baseline capture workflow is documented and reproducible.

## Phase 6 — Empirical Testing, Calibration & Refinement *(Planned)*

**Goal:** Run paired baseline-vs-candidate evaluations across target models/surfaces, publish honest reports (including regressions), and refine instructions based on evidence.

- **Deliverables:** Recorded baseline runs (`evaluation/baselines/`); reproducible evaluation reports (`evaluation/reports/`) documenting model snapshots, dates, trial counts, deltas, negative results, and variance; targeted revisions to `instructions/` and `protocols/` driven by observed failures; updated `CHANGELOG.md`.
- **Key Requirements:** `FR-010`, `REL-003`–`REL-005`, `TEST-004`–`TEST-006`.
- **Exit Criteria:** Paired comparisons exist for `compact/`, `extended/`, `operator/`, and priority protocols across defined task categories; single-run results (if any) are flagged exploratory; critical regressions are resolved or explicitly documented as release blockers.

## Phase 7 — Release Readiness & Open-Source Packaging *(Planned)*

**Goal:** Prepare APEX for public versioned releases with automated CI verification, complete maintainer documentation, and explicit release gates.

- **Deliverables:** CI workflows in `.github/workflows/` running `scripts/validate_repo.py`, `tests/`, and basic secret/hygiene checks; finalized release checklist, installation guide, and compatibility matrix referencing actual empirical reports; maintainer sign-off on copyright/contact placeholders; first tagged release (`v0.1.0` for initial public release, progressing to `v1.0.0` only when all acceptance gates in `TEST-007` are met).
- **Key Requirements:** `NFR-007`, `REL-003`, `SEC-004`, `TEST-007`.
- **Exit Criteria:** CI runs green on every PR; all requirement IDs targeted for the release are verified with traceable evidence; `README.md` installation section transitions from *Not yet released* to verified setup instructions matching the tagged artifact.

---

## Explicitly Unscheduled / Out of Scope

Per [docs/VISION.md](docs/VISION.md), APEX does **not** plan to build:

- Model training, fine-tuning, or hosting pipelines.
- A web frontend, backend API server, chatbot UI, or database.
- Proprietary/closed evaluation harnesses dependent on private user transcripts.
