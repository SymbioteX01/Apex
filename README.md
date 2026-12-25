# APEX — Adaptive Performance & Expert Intelligence

**A structured, evidence-oriented instruction-engineering framework for AI assistants.**

> **Development Status:** Phase 2 — Extended Intelligence Package (pre-release drafts for Compact v1.1 and Extended v1 exist on `feat/extended-v1`; pending live-UI logs and Phase 5–6 empirical evaluation).
> **Installation Status:** **Not yet released.** Pre-release drafts exist in `instructions/compact/` and `instructions/extended/`, with manual UI verification and reproducible benchmarks still pending.

---

## Mission

APEX (**Adaptive Performance & Expert Intelligence**) is an open-source instruction-engineering project designed to improve how AI assistants understand requests, use context, approach problems, evaluate response quality, communicate, and execute tasks.

APEX is **not** a new AI model, chatbot application, backend service, or machine-learning training project. It focuses on modular, bounded, testable natural-language instructions paired with reproducible evaluation artifacts and transparent documentation of platform limits.

See [docs/VISION.md](docs/VISION.md) for product objectives, intended users, and explicit scope boundaries.

## Key Capabilities

Core deliverables are tracked across Phases 1–6 (no empirical performance superiority is claimed yet):

1. **Compact ChatGPT Custom Instructions package** (`instructions/compact/`) — Pre-release `Compact v1.1` (1,481 chars, Free/Go 1,500-char tier; pending `AC-07` UI log).
2. **Extended ChatGPT Custom Instructions package** (`instructions/extended/`) — Pre-release `Extended v1` (4,270 chars, Plus/Pro/Enterprise/Business/Education 5,000-char tier; pending `EX-AC-08` UI log).
3. **Operator-specific instruction package** (`instructions/operator/`) — Agentic execution instructions emphasizing state tracking, minimal actions, post-action verification, irreversible-action confirmation, and prompt-injection resistance. *(Planned: Phase 3)*
4. **Ten specialized intelligence protocols** (`protocols/`) — On-demand domain/workflow protocols that extend core invariants without bloating always-on instructions. *(Planned: Phase 4)*
5. **Reproducible evaluation and benchmarking system** (`evaluation/`) — Task-specific rubrics, versioned datasets, baseline comparisons, and honest empirical reports. *(Planned: Phases 5–6)*

## Architecture Overview

APEX organizes assistant behavior around **ten conceptual intelligence modules** arranged in an adaptive, non-linear pipeline:

`INTENT` → `CONTEXT` → `ROUTE` → `EXPERT` → `REASON` → `EVIDENCE` → `VERIFY` ↔ `REFINE` → `EXECUTE` → `COMMUNICATE`

| Module | Conceptual Role |
| --- | --- |
| `INTENT` | Clarify the actual goal, constraints, scope, and success criteria. |
| `CONTEXT` | Surface relevant facts and conflicts while respecting privacy and scope. |
| `ROUTE` | Scale effort, depth, tool use, and optional protocol selection to task risk and complexity. |
| `EXPERT` | Apply domain-appropriate conventions, terminology, and edge cases without false authority. |
| `REASON` | Decompose complex problems, weigh trade-offs, and test boundary conditions. |
| `EVIDENCE` | Anchor material claims in provided inputs, authoritative sources, or observed tool outputs. |
| `VERIFY` | Check drafts and tool outcomes against requirements, consistency, and safety boundaries. |
| `REFINE` | Repair gaps, tighten prose, and eliminate regressions before delivery. |
| `EXECUTE` | Perform permitted, minimal tool or agent actions safely and verify post-action state. |
| `COMMUNICATE` | Deliver clear, concise, honest responses calibrated to the user's needs. |

**Important architectural distinction:** These ten modules are **conceptual behavioral stages** encoded in natural-language instructions — not executable runtime software, separate model calls, or guaranteed hidden reasoning traces. Supporting code in this repository is limited to lightweight validation and future evaluation tooling. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for details.

## Repository Structure

```text
APEX/
├── README.md                  # Project overview and current status (implemented)
├── LICENSE                    # Apache License 2.0 full text (implemented)
├── CONTRIBUTING.md            # Contribution standards and review checklist (implemented)
├── SECURITY.md                # Security/safety disclosure policy (implemented)
├── CHANGELOG.md               # Keep a Changelog history (implemented)
├── ROADMAP.md                 # Eight-phase development plan (implemented)
├── .gitignore                 # Ignore rules for tooling, secrets, and scratch files (implemented)
├── docs/
│   ├── VISION.md              # Problem statement, mission, users, boundaries (implemented)
│   ├── ARCHITECTURE.md        # Conceptual modules, pipeline, constraints (implemented)
│   ├── DESIGN_PRINCIPLES.md   # Ten engineering principles (implemented)
│   ├── LIMITATIONS.md         # Structural and empirical limitations (implemented)
│   └── REQUIREMENTS.md        # Traceable FR/NFR/REL/SEC/TEST specifications (implemented)
├── instructions/
│   ├── compact/               # Phase 1 pre-release: Compact v1.1 (pending AC-07 UI log)
│   ├── extended/              # Phase 2 pre-release: Extended v1 (pending EX-AC-08 UI log)
│   └── operator/              # Planned: Phase 3 (currently empty)
├── protocols/                 # Planned: Phase 4 — ten specialized protocols (currently empty)
├── evaluation/
│   ├── rubrics/               # Planned: Phase 5 (currently empty)
│   ├── datasets/              # Planned: Phase 5 (currently empty)
│   ├── baselines/             # Planned: Phase 5 (currently empty)
│   └── reports/               # Planned: Phase 6 (currently empty)
├── tests/                     # Budget, Compact v1.1, and Extended v1 static/parity tests
├── scripts/
│   ├── validate_repo.py       # Offline repository integrity validator (stdlib only)
│   ├── instruction_budget.py  # Dual-metric code-point + UTF-16 budget helper (stdlib only)
│   └── instruction_lint.py    # Shared static lint & invariant-parity helpers (stdlib only)
└── .github/
    └── workflows/             # Planned: Phase 7 CI automation (currently empty)
```

> **Note:** Empty directories listed above contain no placeholder files by design; they will be populated in their respective phases. Standard Git does not track empty directories until files are added.

## Development Status

| Area | Status | Details |
| --- | --- | --- |
| Foundation docs & governance | Implemented (Phase 0) | Vision, architecture, design principles, requirements, limitations, roadmap, license, and governance files exist. |
| Repository validator & lint tooling | Implemented (Phases 0–2) | `scripts/validate_repo.py`, `scripts/instruction_budget.py`, and `scripts/instruction_lint.py` (Python stdlib only). |
| Compact v1.1 package | Pre-release draft | `instructions/compact/apex-compact.txt` (1,481 chars, Free/Go); pending formal `AC-07` UI log & Phase 5–6 eval. |
| Extended v1 package | Pre-release draft | `instructions/extended/apex-extended.txt` (4,270 chars, Plus/Pro/Enterprise/Business/Education); pending `EX-AC-08` UI log & Phase 5–6 eval. |
| Operator instructions & 10 protocols | Planned | Not yet authored (Phases 3–4). |
| Evaluation datasets, rubrics, baselines & reports | Planned | No controlled benchmarks have been run (Phases 5–6). |
| Automated CI workflows | Planned | Not yet configured (Phase 7). |

## Roadmap Summary

APEX follows an eight-phase plan (Phase 0 through Phase 7). See [ROADMAP.md](ROADMAP.md) for deliverables, dependencies, and exit criteria.

| Phase | Title | Status |
| --- | --- | --- |
| **Phase 0** | Foundation | Completed |
| **Phase 1** | Compact ChatGPT Custom Instructions | Pre-release draft (`Compact v1.1`, pending `AC-07`) |
| **Phase 2** | Extended ChatGPT Custom Instructions | Pre-release draft (`Extended v1`, pending `EX-AC-08`) |
| **Phase 3** | Operator-Specific Instruction Package | Planned |
| **Phase 4** | Ten Specialized Intelligence Protocols | Planned |
| **Phase 5** | Evaluation & Benchmarking Framework | Planned |
| **Phase 6** | Empirical Testing, Calibration & Refinement | Planned |
| **Phase 7** | Release Readiness & Open-Source Packaging | Planned |

## Installation

**Not yet released.** There are currently no installable packages, published releases, or finalized Custom Instructions text to copy into ChatGPT or Operator. Do not treat Phase 0 documentation as deployable instructions.

To verify the Phase 0 foundation repository locally (requires Python 3.10+ with no external packages):

```bash
python scripts/validate_repo.py
```

## Contributing

Contributions are welcome once you have reviewed [CONTRIBUTING.md](CONTRIBUTING.md), [docs/DESIGN_PRINCIPLES.md](docs/DESIGN_PRINCIPLES.md), and [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md). Please do not submit invented benchmark claims, leaked system prompts, credentials, or personal data.

For security issues, prompt-injection regressions, hierarchy bypasses, or unsafe instruction guidance, follow [SECURITY.md](SECURITY.md) rather than opening public issues with actionable exploits.

## License

APEX is licensed under the **Apache License, Version 2.0**. See [LICENSE](LICENSE) for the complete license text.
