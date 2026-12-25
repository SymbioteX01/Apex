# Contributing to APEX

Thank you for your interest in contributing to **APEX — Adaptive Performance & Expert Intelligence**.

> **Current State:** Phase 0 is completed. Pre-release `Compact v1.1` and `Extended v1` packages are implemented (live UI verification pending). Empirical performance superiority is not established, Phase 3 has not started, and no CI automation exists yet in `.github/workflows/` (planned for Phase 7).

## What Makes a Good Contribution

APEX prioritizes **engineering rigor, clarity, honesty, and empirical grounding** over volume. Strong contributions:

- Trace directly to one or more requirement IDs in [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) and align with [docs/DESIGN_PRINCIPLES.md](docs/DESIGN_PRINCIPLES.md).
- Respect the current development phase in [ROADMAP.md](ROADMAP.md) (do not prematurely introduce out-of-scope backends, frontends, databases, or speculative features).
- Clearly label capabilities as `Implemented`, `Planned`, or `Experimental`.
- Keep wording concise, unambiguous, and minimally redundant (`DP-09`).
- Back performance or improvement claims with reproducible empirical artifacts once Phases 5–6 establish the evaluation harness.

## Before Opening a Pull Request

1. Read [docs/VISION.md](docs/VISION.md), [docs/DESIGN_PRINCIPLES.md](docs/DESIGN_PRINCIPLES.md), and [docs/LIMITATIONS.md](docs/LIMITATIONS.md).
2. Confirm your change stays within scope and does not violate Apache 2.0 licensing (`NFR-008`).
3. Verify no credentials, API keys, private transcripts, PII, leaked system prompts, or copyrighted proprietary material are included (`SEC-004`, `SEC-005`).
4. Run the offline repository validator:

   ```bash
   python scripts/validate_repo.py
   ```

   Fix any reported errors before submitting.

## Branching and Commit Conventions

- Create one focused topic branch per logical change (e.g., `docs/clarify-limits`, `feat/compact-core`, `test/link-checker`).
- Use [Conventional Commits](https://www.conventionalcommits.org/) for commit messages:
  - `feat:` — new instruction package, protocol, dataset, or script capability.
  - `fix:` — bug fix in an instruction defect, broken link, rubric error, or script.
  - `docs:` — documentation-only changes.
  - `test:` — validation checks, unit tests, or negative test fixtures.
  - `chore:` — repository hygiene, tooling config, or maintenance without behavioral change.
  - `refactor:` — restructuring wording or files without changing intended behavior.
- Keep commits small and logically scoped. Do not mix unrelated edits into a single commit.

## Contribution Rules by Artifact Type

### Documentation (`docs/`, root `*.md`)

- Maintain consistent terminology (including the exact ten conceptual module names: `INTENT`, `CONTEXT`, `ROUTE`, `EXPERT`, `REASON`, `EVIDENCE`, `VERIFY`, `REFINE`, `EXECUTE`, `COMMUNICATE`).
- Use valid relative Markdown links and avoid absolute local filesystem paths.
- Do not claim unbuilt features already exist or cite unverified metrics.

### Instruction Packages (`instructions/`) — Phases 1–3 (Phases 1–2 Pre-release; Phase 3 Planned)

- Must stay strictly within the verified target character budget declared for the package (`NFR-001`).
- Must preserve the principle conflict-resolution order in [docs/DESIGN_PRINCIPLES.md](docs/DESIGN_PRINCIPLES.md) (`DP-07` safety and instruction hierarchy first).
- Must not introduce hierarchy overrides, jailbreak framing, or access-control/CAPTCHA bypass rules (`SEC-001`, `SEC-006`).
- Must explain what behavioral problem the edit solves and how it avoids regressing unrelated task classes.

### Specialized Protocols (`protocols/`) — Planned Phase 4

- Must declare purpose, activation criteria, module mapping, compatibility with `compact/`/`extended/`/`operator/`, manual vs. automatic loading assumptions, and explicit limitations (`FR-004`, `FR-012`).
- Must deepen rather than contradict core instruction invariants.

### Evaluation Artifacts (`evaluation/`, `tests/`) — Planned Phases 5–6

- Datasets must contain synthetic or rigorously anonymized inputs with explicit provenance (`SEC-005`).
- Reports must record exact date, platform, model identifier (as exposed), instruction version/commit, dataset version, rubric version, trial count, and limitations (`REL-004`, `REL-005`, `TEST-006`).
- Separate deterministic checks from subjective or LLM-as-judge rubric scores (`TEST-005`).
- Report negative results, regressions, and inconclusive runs candidly; never cherry-pick outputs.

### Scripts (`scripts/`)

- Use the Python standard library only unless an external dependency is explicitly justified and approved (`NFR-003`).
- Target Python 3.10+ and cross-platform behavior (Windows, macOS, Linux).

## Review Requirements

Before merge, maintainers will verify:

- [ ] Change matches scope, phase, and relevant requirement IDs (`FR-`/`NFR-`/`REL-`/`SEC-`/`TEST-`).
- [ ] `python scripts/validate_repo.py` passes with exit code `0`.
- [ ] No invented benchmarks, fabricated citations, or unverified capability claims.
- [ ] Security and privacy checks pass (`SEC-001`–`SEC-006`): no secrets, PII, hierarchy bypasses, or unsafe Operator directives.
- [ ] Documentation, `CHANGELOG.md` (under `[Unreleased]` for user-visible changes), and cross-references remain consistent.
- [ ] Licensing and attribution are compatible with Apache License 2.0.

## Licensing of Contributions

By submitting a contribution to this repository, you agree that your contribution will be licensed under the [Apache License, Version 2.0](LICENSE) (see Section 5, "Submission of Contributions").

## Reporting Security or Safety Issues

Do **not** open public issues for exploitable prompt-injection bypasses, leaked credentials, or unsafe instruction flaws. Follow [SECURITY.md](SECURITY.md).
