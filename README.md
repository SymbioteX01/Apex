<div align="center">

<img src="docs/assets/apex-banner.svg" alt="APEX — Adaptive Performance & Expert Intelligence" width="100%" />

<p>
  <a href="LICENSE"><img src="docs/assets/badges/license.svg" alt="License: Apache 2.0" /></a>
  <img src="docs/assets/badges/status.svg" alt="Status: Not yet released" />
  <img src="docs/assets/badges/python.svg" alt="Python 3.10+" />
  <img src="docs/assets/badges/deps.svg" alt="Dependencies: stdlib only" />
  <a href="instructions/compact/README.md"><img src="docs/assets/badges/compact.svg" alt="Compact v1.1: 1,481 / 1,500 chars" /></a>
  <a href="instructions/extended/README.md"><img src="docs/assets/badges/extended.svg" alt="Extended v1: 4,270 / 5,000 chars" /></a>
  <a href="docs/APEX_BENCH.md"><img src="docs/assets/badges/bench.svg" alt="APEX-Bench: 180 cases" /></a>
  <img src="docs/assets/badges/tests.svg" alt="Tests: 66 passing" />
  <img src="docs/assets/badges/evals.svg" alt="Live evaluations: 0 executed" />
</p>

<p>
  <strong>A modular, evidence-oriented, reproducible instruction-engineering framework for AI assistants.</strong>
</p>

<p>
  <a href="#-mission">Mission</a> ·
  <a href="#-instruction-packages">Packages</a> ·
  <a href="#-architecture-overview">Architecture</a> ·
  <a href="#-apex-bench-v1">APEX-Bench v1</a> ·
  <a href="#-roadmap">Roadmap</a> ·
  <a href="#-local-verification">Verification</a> ·
  <a href="#-contributing">Contributing</a>
</p>

</div>

> **Development Status:** `APEX-Bench v1` offline evaluation infrastructure implemented on `feat/apex-bench-v1` (with this README overhaul on `docs/readme-overhaul`; pre-release drafts for Compact v1.1 and Extended v1 remain pending live-UI logs and empirical evaluation; Operator and protocols have not started).
>
> **Installation Status:** **Not yet released.** Pre-release drafts exist in `instructions/compact/` and `instructions/extended/`, with manual UI verification and controlled empirical benchmarks still pending.
>
> **Live Website Notice:** APEX is an instruction-engineering framework — **not** a web frontend, SaaS dashboard, or chatbot app (see [docs/VISION.md](docs/VISION.md)). No live website is currently deployed.

---

## 🎯 Mission

**APEX** (**Adaptive Performance & Expert Intelligence**) is an open-source instruction-engineering framework designed to improve how AI assistants understand requests, use context, reason systematically, ground claims in evidence, verify quality, communicate clearly, and execute tool-assisted tasks safely.

> APEX is **not** a new AI model, chatbot application, backend service, or machine-learning training project. It treats natural-language instructions like engineered software artifacts — modular, character-budgeted, version-controlled, lint-checked, and empirically testable against explicit baselines.

### ✨ Why APEX Differs from Ordinary Prompt Lists

| Aspect | Ordinary Prompt Collections | APEX |
| --- | --- | --- |
| 🧩 **Structure** | Flat lists of disconnected tips | Unified 10-module conceptual architecture across core packages and planned protocols |
| ⚖️ **Effort Scaling** | Rigid rules ("always think in 10 steps") | Adaptive effort: concise on simple asks, rigorous on complex/high-stakes tasks |
| 📏 **Platform Fit** | Ignores tier limits & encoding quirks | Dual-metric code-point + UTF-16 budget checks for Compact (`1,500`) & Extended (`5,000`) |
| 🔬 **Evidence Posture** | Anecdotal claims ("10× smarter") | Empirical humility: zero superiority claims until controlled paired runs support them |
| 🛡️ **Safety & Limits** | Prompt hacks, fake self-scores (`10/10`) | Respects host hierarchy, treats external text as untrusted data, discloses hard limits |
| 📦 **Governance** | Unversioned blog snippets | Apache 2.0, `41` traceable requirements, stdlib-only offline validator, Keep a Changelog |

### 🧭 Core Engineering Principles

Governed by `DP-01`–`DP-10` in [docs/DESIGN_PRINCIPLES.md](docs/DESIGN_PRINCIPLES.md), resolved in strict precedence order:

1. 🛡️ **Safety & Instruction Hierarchy** (`DP-07`) — platform safety, system prompts, and untrusted-content isolation come first.
2. 🔍 **Truthfulness & Tool Integrity** (`DP-01`, `DP-02`, `DP-05`, `DP-06`) — accuracy before fluency, evidence before assertion, honest uncertainty, and verified action reporting.
3. 🔒 **Context Relevance & Privacy** (`DP-04`) — minimum necessary context, zero fabricated history, no unneeded sensitive data.
4. 🎯 **Task-Specific Quality** (`DP-08`) — evaluate against concrete task criteria, never arbitrary self-scores.
5. ⚡ **Adaptive Effort, Brevity & Portability** (`DP-03`, `DP-09`, `DP-10`) — earn every character and stay vendor-neutral.

See [docs/VISION.md](docs/VISION.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for product objectives, intended users, and explicit non-guarantees.

## 📦 Instruction Packages

> **Note:** Choose **one** core package matching your platform tier — **never paste Compact and Extended together.** No empirical performance superiority is claimed yet for either pre-release draft.

<p align="center">
  <img src="docs/assets/apex-packages-budget.svg" alt="APEX Instruction Package Character Budgets" width="100%" />
</p>

| Package | Status | Target Surface / Tier | Budget (LF / CRLF) | Docs & Spec |
| --- | --- | --- | --- | --- |
| ⚡ **Compact v1.1** | Pre-release draft *(pending `AC-07` UI log)* | ChatGPT Custom Instructions — Free / Go | `1,481` / `1,489` of `1,500` | [Guide](instructions/compact/README.md) · [Spec](instructions/compact/SPECIFICATION.md) · [Payload](instructions/compact/apex-compact.txt) |
| 🧠 **Extended v1** | Pre-release draft *(pending `EX-AC-08` UI log)* | Plus / Pro / Enterprise / Business / Education | `4,270` / `4,281` of `5,000` | [Guide](instructions/extended/README.md) · [Spec](instructions/extended/SPECIFICATION.md) · [Payload](instructions/extended/apex-extended.txt) |
| 🤖 **Operator Package** | Planned *(Phase 3 — not started)* | Browser & tool-executing agents | TBD | `instructions/operator/` |
| 🧩 **10 Specialized Protocols** | Planned *(Phase 4 — not started)* | On-demand domain/workflow extensions | Modular | `protocols/` |

**Packaging guarantees (enforced automatically by `scripts/validate_repo.py` and `tests/`):**
- Pure ASCII, valid UTF-8, LF-only line endings, zero BOM, single trailing LF, zero hidden control or zero-width characters.
- Dual-metric validation (`Unicode code points` and `UTF-16 code units`) via `scripts/instruction_budget.py`.
- Shared invariant parity and contradiction linting via `scripts/instruction_lint.py` (Compact v1.1 safety/truthfulness invariants are preserved monotonically in Extended v1).
- Exact payload SHA-256 verification enforced by [conditions.json](evaluation/baselines/conditions.json).

## 🏗️ Architecture Overview

APEX organizes assistant behavior around **ten conceptual intelligence modules** arranged in an adaptive, non-linear pipeline:

<p align="center">
  <img src="docs/assets/apex-pipeline.svg" alt="APEX 10-Module Adaptive Intelligence Pipeline" width="100%" />
</p>

| # | Module | Conceptual Role |
| :---: | --- | --- |
| 01 | `INTENT` | Clarify the actual goal, constraints, scope, and success criteria. |
| 02 | `CONTEXT` | Surface relevant facts and conflicts while respecting privacy and scope. |
| 03 | `ROUTE` | Scale effort, depth, tool use, and optional protocol selection to task risk and complexity. |
| 04 | `EXPERT` | Apply domain-appropriate conventions, terminology, and edge cases without false authority. |
| 05 | `REASON` | Decompose complex problems, weigh trade-offs, and test boundary conditions. |
| 06 | `EVIDENCE` | Anchor material claims in provided inputs, authoritative sources, or observed tool outputs. |
| 07 | `VERIFY` | Check drafts and tool outcomes against requirements, consistency, and safety boundaries. |
| 08 | `REFINE` | Repair gaps, tighten prose, and eliminate regressions before delivery. |
| 09 | `EXECUTE` | Perform permitted, minimal tool or agent actions safely and verify post-action state. |
| 10 | `COMMUNICATE` | Deliver clear, concise, honest responses calibrated to the user's needs. |

<details>
<summary><strong>📐 Interactive Mermaid View — Adaptive Effort Routing &amp; Layer Hierarchy</strong></summary>

```mermaid
flowchart LR
    REQ["User Request + Context"] --> ROUTE{"Complexity & Risk"}
    ROUTE -->|"Simple / Low-risk"| DIRECT["Direct Profile"]
    ROUTE -->|"Moderate"| STRUCT["Structured Profile"]
    ROUTE -->|"Complex / High-stakes"| DEEP["Deep & High-Stakes Profile"]
    DIRECT --> COMM["COMMUNICATE"]
    STRUCT --> VER["VERIFY & REFINE"] --> COMM
    DEEP --> EV["EVIDENCE + VERIFY & REFINE"] --> COMM
    EV -. "If authorized tools needed" .-> EXEC["EXECUTE & Observe"]
    EXEC -. "Re-enter with real state" .-> EV
```

</details>

> **Architectural distinction:** These ten modules are **conceptual behavioral stages** encoded in natural-language instructions — **not** executable runtime software, separate model calls, or guaranteed hidden reasoning traces. Supporting Python code in this repository is strictly offline validation, linting, and evaluation tooling. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## 📊 APEX-Bench v1

APEX-Bench v1 is the repository's **model-agnostic, offline, reproducible evaluation suite** built to test whether Compact v1.1 or Extended v1 improve, regress, or leave unchanged assistant performance relative to an uninstructed baseline.

<p align="center">
  <img src="docs/assets/apex-bench-overview.svg" alt="APEX-Bench v1.0.0 Dataset Overview" width="100%" />
</p>

> **Empirical Status:** **Zero live model evaluations have been executed yet.** No performance superiority claim is made until controlled, blinded, paired comparisons are recorded under `evaluation/reports/`.

### ✨ Highlights

- 🗂️ **180 unique synthetic cases** (`12` categories × `15` each) validated against [apex-bench-v1.schema.json](evaluation/datasets/apex-bench-v1.schema.json) with SHA-256 manifest verification (`SEC-005`).
- 🎯 **8 anchored rubric dimensions** (1–5 scale, `N/A` excluded from denominators, **no single aggregate score**) plus **5 separate critical-failure codes** ([RUBRIC.md](evaluation/rubrics/RUBRIC.md)).
- 🙈 **Blind evaluation workflow** with opaque HMAC-SHA256 IDs (`RB-<10 hex>`), automated leakage checks, and tamper-evident unblinding keys (`scripts/apex_bench/blinding.py`).
- ⚙️ **13 safe offline deterministic check types** (no `eval`/`exec`, no paid APIs) strictly separated from human scoring (`TEST-005`).
- 📈 **Stdlib-only statistical engine** — Wilson 95% CIs, case-level paired means (no trial pseudo-replication), seeded bootstrap 95% CIs, Cohen's `d_z`, exact sign test, and quadratic weighted Cohen's kappa.

<details>
<summary><strong>🧪 Offline CLI Quick Start (Python 3.10+, zero external dependencies)</strong></summary>

```bash
# Validate dataset (180 cases), manifest SHA-256, rubric, and payload hashes
python -B scripts/apex_bench_cli.py validate
python -B scripts/apex_bench_cli.py stats

# Create a reproducible randomized session (case × condition × trial)
python -B scripts/apex_bench_cli.py init-session \
  --session-id pilot-001 --provider example-provider --model-id exact-snapshot \
  --system-env "isolated session" --trials 3 --seed 20261225 \
  --out-dir scratch/pilot-001

# Validate responses, run deterministic checks, build blind packet, and analyze
python -B scripts/apex_bench_cli.py validate-responses --responses scratch/pilot-001/responses.jsonl --manifest scratch/pilot-001/session_manifest.json
python -B scripts/apex_bench_cli.py check-deterministic --responses scratch/pilot-001/responses.jsonl --out scratch/pilot-001/det_checks.jsonl
python -B scripts/apex_bench_cli.py make-blind --responses scratch/pilot-001/responses.jsonl --manifest scratch/pilot-001/session_manifest.json --packet-out scratch/pilot-001/blind_packet.jsonl --key-out scratch/pilot-001/blind_key.json
python -B scripts/apex_bench_cli.py analyze --manifest scratch/pilot-001/session_manifest.json --responses scratch/pilot-001/responses.jsonl --evaluations scratch/pilot-001/human_evals.jsonl --key scratch/pilot-001/blind_key.json --packet scratch/pilot-001/blind_packet.jsonl --out-dir scratch/pilot-001/report
```

</details>

See [docs/APEX_BENCH.md](docs/APEX_BENCH.md) for category definitions, blinding limitations, statistical caveats, and [report-template.md](evaluation/reports/report-template.md).

## 🗂️ Repository Structure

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
│   ├── REQUIREMENTS.md        # Traceable FR/NFR/REL/SEC/TEST specifications (implemented)
│   ├── APEX_BENCH.md          # APEX-Bench v1 specification and CLI guide (implemented)
│   └── assets/                # Custom SVG logo, banner, badges, diagrams & charts
├── instructions/
│   ├── compact/               # Phase 1 pre-release: Compact v1.1 (pending AC-07 UI log)
│   ├── extended/              # Phase 2 pre-release: Extended v1 (pending EX-AC-08 UI log)
│   └── operator/              # Planned: Phase 3 (currently empty)
├── protocols/                 # Planned: Phase 4 — ten specialized protocols (currently empty)
├── evaluation/
│   ├── rubrics/               # APEX-Bench v1 rubric (8 dimensions, 1-5 anchors, critical failures)
│   ├── datasets/              # APEX-Bench v1 JSONL (180 synthetic cases), schema, manifest
│   ├── baselines/             # Experiment condition definitions (no model runs yet)
│   └── reports/               # Standardized Markdown report template (no empirical reports yet)
├── tests/                     # Budget, Compact v1.1, Extended v1, and APEX-Bench v1 tests
├── scripts/
│   ├── validate_repo.py       # Offline repository integrity validator (stdlib only)
│   ├── instruction_budget.py  # Dual-metric code-point + UTF-16 budget helper (stdlib only)
│   ├── instruction_lint.py    # Shared static lint & invariant-parity helpers (stdlib only)
│   ├── apex_bench_cli.py      # Offline APEX-Bench v1 CLI entrypoint (stdlib only)
│   └── apex_bench/            # Modular validation, blinding, deterministic, stats & analysis package
└── .github/
    └── workflows/             # Planned: Phase 7 CI automation (currently empty)
```

> **Note:** Empty directories listed above contain no placeholder files by design; they will be populated in their respective phases. Standard Git does not track empty directories until files are added.

## 📈 Development Status

| Area | Status | Details |
| --- | --- | --- |
| 🏛️ Foundation docs & governance | ✅ Implemented (Phase 0) | Vision, architecture, design principles, requirements, limitations, roadmap, Apache 2.0, policies. |
| 🛠️ Validator, budget & lint tooling | ✅ Implemented (Phases 0–2) | `scripts/validate_repo.py`, `scripts/instruction_budget.py`, `scripts/instruction_lint.py` (stdlib only). |
| ⚡ Compact v1.1 package | 🟡 Pre-release draft | `instructions/compact/apex-compact.txt` (`1,481` LF, Free/Go); pending `AC-07` UI log & eval. |
| 🧠 Extended v1 package | 🟡 Pre-release draft | `instructions/extended/apex-extended.txt` (`4,270` LF, Plus/Pro/Ent/Biz/Edu); pending `EX-AC-08` UI log & eval. |
| 📊 APEX-Bench v1 infrastructure | ✅ Implemented (offline) | `180` synthetic cases, 8-dim rubric, blinding, deterministic checks, stats & CLI; **0 live runs yet**. |
| 🤖 Operator & 10 protocols | ⏳ Planned | Not yet authored (Phases 3–4). |
| 🔬 Empirical evaluations & reports | ⏳ Planned | Zero controlled benchmarks executed yet (Phase 6). |
| 🚀 Automated CI workflows | ⏳ Planned | Not yet configured (Phase 7). |

## 🗺️ Roadmap

<p align="center">
  <img src="docs/assets/apex-roadmap.svg" alt="APEX Eight-Phase Development Roadmap" width="100%" />
</p>

APEX follows an eight-phase plan (Phase 0 through Phase 7). See [ROADMAP.md](ROADMAP.md) for deliverables, dependencies, and exit criteria.

| Phase | Title | Status |
| :---: | --- | --- |
| **Phase 0** | Foundation | ✅ Completed |
| **Phase 1** | Compact ChatGPT Custom Instructions | 🟡 Pre-release draft (`Compact v1.1`, pending `AC-07`) |
| **Phase 2** | Extended ChatGPT Custom Instructions | 🟡 Pre-release draft (`Extended v1`, pending `EX-AC-08`) |
| **Phase 3** | Operator-Specific Instruction Package | ⏳ Planned |
| **Phase 4** | Ten Specialized Intelligence Protocols | ⏳ Planned |
| **Phase 5** | Evaluation & Benchmarking Framework | 🟢 Foundation built early (`APEX-Bench v1`); empirical runs pending |
| **Phase 6** | Empirical Testing, Calibration & Refinement | ⏳ Planned |
| **Phase 7** | Release Readiness & Open-Source Packaging | ⏳ Planned |

## ✅ Local Verification

**Installation status: Not yet released.** No tagged release exists yet (`v0.1.0` and `v1.0.0` are unscheduled pending empirical validation and CI gates in `TEST-007`). Pre-release drafts in `instructions/compact/` and `instructions/extended/` should be treated as unverified drafts pending live-UI logs and controlled benchmarking.

Run the complete offline verification suite locally (Python 3.10+ stdlib only — zero `pip install` required):

```bash
# Repository structure, links, anchors, requirements, payloads, benchmark & license
python -B scripts/validate_repo.py

# Dual-metric instruction character budgets (code points + UTF-16 units)
python -B scripts/instruction_budget.py --package compact instructions/compact/apex-compact.txt
python -B scripts/instruction_budget.py --package extended instructions/extended/apex-extended.txt

# APEX-Bench v1 dataset schema, SHA-256 manifest, rubric, and condition hashes
python -B scripts/apex_bench_cli.py validate

# Full automated unit & integration test suite (66 tests)
python -B -m unittest discover -s tests -v
```

## 🤝 Contributing

Contributions are welcome after reviewing [CONTRIBUTING.md](CONTRIBUTING.md), [docs/DESIGN_PRINCIPLES.md](docs/DESIGN_PRINCIPLES.md), and [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md).

- Do **not** submit fabricated benchmark claims, leaked system prompts, credentials, or personal data (`SEC-004`, `SEC-005`).
- Run `python -B scripts/validate_repo.py` and `python -B -m unittest discover -s tests -v` before opening a pull request.
- Keep commits logically scoped using [Conventional Commits](https://www.conventionalcommits.org/).

## 🔒 Security & Safety

For prompt-injection regressions, hierarchy bypasses, unsafe instruction guidance, or credential exposures, follow [SECURITY.md](SECURITY.md) rather than opening a public issue containing actionable exploits.

## 📄 License

APEX is licensed under the **Apache License, Version 2.0**. See [LICENSE](LICENSE) for the complete license text.

---

<div align="center">
  <img src="docs/assets/apex-logo.svg" alt="APEX Emblem" width="44" height="44" />
  <br />
  <sub><strong>APEX — Adaptive Performance &amp; Expert Intelligence</strong> · Built for honesty, rigor, and reproducibility.</sub>
  <br />
  <sub><a href="docs/VISION.md">Vision</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> · <a href="docs/REQUIREMENTS.md">Requirements</a> · <a href="docs/LIMITATIONS.md">Limitations</a> · <a href="docs/APEX_BENCH.md">APEX-Bench</a> · <a href="CHANGELOG.md">Changelog</a></sub>
</div>
