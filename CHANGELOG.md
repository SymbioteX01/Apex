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

### Notes

- No Custom Instructions packages, specialized intelligence protocols, evaluation datasets, baselines, benchmark reports, automated CI workflows, or instruction test suites exist yet. All remain planned for Phases 1–7.
