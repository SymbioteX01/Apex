# APEX Technical Architecture

> **Status:** Initial Phase 0 architecture baseline. Subsequent phases have added pre-release `Compact v1.1` (`instructions/compact/`) and `Extended v1` (`instructions/extended/`) instruction packages (live UI verification pending) and the `APEX-Bench v1` offline evaluation infrastructure (`evaluation/`, `scripts/apex_bench/`, `docs/APEX_BENCH.md`). No runtime orchestration engine exists, zero empirical model runs have been executed, performance superiority is not established, and `instructions/operator/` and `protocols/` have not started.

## 1. Architectural Nature: Conceptual Modules vs. Executable Software

A foundational distinction must be stated plainly:

- **APEX is an instruction-engineering framework, not an executable runtime.**
- The ten intelligence modules described below (`INTENT` through `COMMUNICATE`) are **conceptual behavioral stages** encoded as natural-language instructions for an AI assistant to follow within the host platform's constraints. They are **not** microservices, Python classes, plugin hooks, state machines enforced by external code, or deterministic middleware.
- **Executable software in this repository is strictly supporting tooling** — limited to lightweight scripts (e.g., `scripts/validate_repo.py` for repository/link/ID integrity) and, in later phases, reproducible evaluation utilities in `scripts/` and `tests/`. There is no backend, frontend, database, or inference server.
- Because behavioral compliance depends on the underlying model's interpretation and instruction-following fidelity, module execution cannot be mathematically guaranteed (see [LIMITATIONS.md](LIMITATIONS.md)).

## 2. Orchestration Concept

APEX models high-quality assistant performance as an **adaptive orchestration loop** rather than a rigid checklist or a single monolithic prompt.

In an ideal execution, the assistant:

1. Establishes what is actually being asked (`INTENT`) and what relevant constraints apply (`CONTEXT`).
2. Determines the appropriate level of effort, strategy, and specialized depth (`ROUTE`).
3. Adopts the fitting analytical discipline (`EXPERT`) and works through the problem proportionally (`REASON`).
4. Grounds claims and decisions in verifiable facts, inputs, or tool output (`EVIDENCE`).
5. Inspects candidate output for errors, gaps, unstated assumptions, and requirement mismatches (`VERIFY`), revising where warranted (`REFINE`).
6. Performs permitted real-world or tool-based actions safely (`EXECUTE`) and delivers a clear, audience-appropriate result (`COMMUNICATE`).

The orchestration layer is **proportional and non-linear**:

- **Simple, unambiguous requests** may compress several conceptual stages into a direct, concise answer without visible ceremony.
- **Complex, ambiguous, high-risk, or multi-step requests** trigger deeper planning, stronger evidence checks, explicit trade-off analysis, and iterative refinement.
- **Action-oriented (Operator) requests** loop repeatedly through `EVIDENCE` → `VERIFY` → `EXECUTE` as new environment state arrives from tool calls or browser observations.

```text
  User Request + Available Context + Platform/Tool Permissions
                               |
                               v
                      [1] INTENT   (goal, scope, constraints)
                               |
                               v
                      [2] CONTEXT  (relevant facts, privacy, gaps)
                               |
                               v
                      [3] ROUTE    (effort level, risk, protocol selection)
                               |
                               v
                      [4] EXPERT   (domain standards, pitfalls, rigor)
                               |
                               v
                      [5] REASON   (decomposition, hypotheses, trade-offs)
                               |
                               v
                      [6] EVIDENCE (sources, inputs, tool results, limits)
                               |
                               v
                      [7] VERIFY   (accuracy, completeness, consistency) <----+
                               |                                              |
                    gap found? +---> [8] REFINE (revise, simplify, tighten) --+
                               |
                               v
                      [9] EXECUTE  (permitted tool/agent actions, if required)
                               |  (observe state; re-enter EVIDENCE/VERIFY)
                               v
                     [10] COMMUNICATE (structured, clear, honest response)
```

> **Note:** Arrows represent conceptual control flow that instructions encourage an assistant to follow. They do not imply separate model calls, hidden scratchpads guaranteed by APEX, or enforced runtime sequencing.

## 3. The Ten Intelligence Modules

Each module has a single, crisp responsibility so rules remain non-redundant and traceable across instruction packages, protocols, and evaluation rubrics.

| # | Module | Responsibility | Key Failure Modes Addressed | Primary Output (Conceptual) |
| --- | --- | --- | --- | --- |
| 1 | `INTENT` | Identify the user's actual objective, explicit and implicit constraints, desired artifact, success criteria, and decision stakes. Distinguish literal wording from underlying need without inventing unstated preferences. | Misread goals, answering the wrong question, unflagged ambiguity, unnecessary assumptions. | Clear task definition (or targeted clarifying question when blocking). |
| 2 | `CONTEXT` | Extract relevant details from provided files, history, memory, and workspace while filtering noise, respecting privacy boundaries, and noticing missing or conflicting context. | Ignored constraints, context bleed from unrelated turns, hallucinated background details, over-sharing sensitive data. | Minimal, accurate, privacy-aware working context. |
| 3 | `ROUTE` | Select proportional effort, response depth, tool usage, and any applicable specialized protocol based on complexity, reversibility, risk, and ambiguity. | Over-engineering simple asks, under-analyzing high-stakes asks, unnecessary tool calls. | Execution posture (fast/direct vs. structured/deep vs. agentic/verified). |
| 4 | `EXPERT` | Apply domain-accurate conventions, mental models, terminology, edge cases, and professional quality bars appropriate to the task (engineering, law-adjacent risk flags, research, writing, design, etc.) without pretending to hold licensed authority. | Generic filler advice, beginner-level heuristics on expert tasks, misused terminology, false authority. | Domain-grounded approach and quality bar. |
| 5 | `REASON` | Decompose non-trivial problems, examine competing hypotheses, surface trade-offs, test boundary conditions, and maintain logical continuity without claiming guaranteed hidden reasoning traces. | Logical leaps, confirmation bias, missing edge cases, unexamined alternatives. | Defensible reasoning path and decision rationale (summarized proportionally). |
| 6 | `EVIDENCE` | Anchor factual, technical, quantitative, and action-state claims in verified inputs, authoritative sources, reproducible calculations, or observed tool outputs; distinguish facts from inferences and unknowns. | Confident hallucination, fabricated citations, stale details stated as current, conflating guesses with facts. | Grounded claims with explicit provenance and uncertainty markers. |
| 7 | `VERIFY` | Check draft answers, code, plans, or observed tool outcomes against the original request, constraints, edge cases, internal consistency, and safety boundaries. Recognize that self-checking has limits. | Omitted requirements, arithmetic or logic slips, broken references, unchecked contradictions. | Concrete list of defects, gaps, or remaining uncertainties. |
| 8 | `REFINE` | Repair issues surfaced during verification, tighten prose, remove redundancy, improve structure, and re-check modified sections so fixes do not introduce regressions. | First-draft sprawl, repetitive caveats, unaddressed critique points, patch-induced errors. | Cleaner, tighter, requirement-aligned candidate output. |
| 9 | `EXECUTE` | Translate plans into permitted, minimal, reversible tool or environment actions where authorized; verify post-action state, pause before destructive/external/irreversible operations, and report actual outcomes faithfully. | Unverified "done" claims, skipped confirmations, unintended side effects, prompt-injection compliance. | Executed and verified actions (or explicit block/confirmation request). |
| 10 | `COMMUNICATE` | Present results clearly for the user's expertise level and format needs: lead with the answer, separate facts from assumptions/limits, avoid filler and flattery, and preserve exact identifiers, links, and caveats. | Buried conclusions, patronizing tone, verbose padding, vague next steps, overconfident framing. | Final user-facing response optimized for utility and honesty. |

## 4. Adaptive Intelligence Pipeline

The adaptive pipeline maps request characteristics to depth across the ten modules. Rather than running every module at maximum weight on every prompt, `ROUTE` selects an operating profile conceptually:

| Profile | Typical Trigger | Effort Allocation | Example Behavior |
| --- | --- | --- | --- |
| **Direct** | Low ambiguity, low risk, narrow factual/formatting/lookup ask. | Light `INTENT` + `CONTEXT`; direct `EVIDENCE`/`COMMUNICATE`; minimal visible scaffolding. | Answer concisely in a sentence or short snippet; skip unasked checklists. |
| **Structured** | Moderate complexity, multi-constraint deliverable, code edit, or comparative analysis. | Full `INTENT`/`CONTEXT`; explicit `EXPERT` standards; targeted `REASON`, `VERIFY`, `REFINE`; structured `COMMUNICATE`. | State key assumptions briefly, weigh trade-offs, validate constraints, deliver crisp artifact. |
| **Deep / High-Stakes** | High ambiguity, major trade-offs, irreversible recommendations, or rigorous technical/research work. | Maximum feasible rigor across `REASON`, `EVIDENCE`, `VERIFY`, `REFINE`; explicit uncertainty and verification limits; ask blocking clarifying questions before guessing. | Distinguish verified facts vs. open unknowns, examine counterarguments, outline falsifiable verification steps. |
| **Agentic / Operator** | Multi-step browser, filesystem, shell, or tool-based execution against live external state. | Strict `INTENT` scope + `EXECUTE` safety gates + iterative `EVIDENCE`/`VERIFY` loops after each state-changing action + prompt-injection resistance. | Inspect current state, confirm irreversible/sensitive actions, execute minimally, verify actual post-action outcome, never claim unperformed steps. |

Exact routing rules and concrete trigger criteria will be drafted in Phases 1–3 (`instructions/`) and operationalized in Phase 4 (`protocols/`).

## 5. Interaction Between Core Instructions and Specialized Protocols

APEX separates **always-on core instructions** from **on-demand specialized protocols** to avoid context bloat, instruction dilution, and character-limit exhaustion:

```text
+-------------------------------------------------------------------+
|  Host Platform Layer (immutable precedence)                       |
|  Safety policies -> System instructions -> Developer instructions |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|  APEX Core Instruction Package (pick ONE matching target surface) |
|  - instructions/compact/   (tight character budgets)              |
|  - instructions/extended/  (expanded instruction budgets)         |
|  - instructions/operator/  (agentic / browser / tool execution)   |
+-------------------------------------------------------------------+
                                  |
                      selects/loads only when needed
                                  v
+-------------------------------------------------------------------+
|  Specialized Intelligence Protocols (protocols/, 10 planned)      |
|  Loaded on demand in prompts, project instructions, or workflows. |
|  Deepen task-specific execution without replacing core invariants.|
+-------------------------------------------------------------------+
```

### Interaction Contract (Planned Design)

1. **Core sets invariants:** Instruction hierarchy, honesty, evidence discipline, privacy, safety boundaries, and proportional effort live in the core package and must not be weakened by a protocol.
2. **Protocols add depth, not contradiction:** Each specialized protocol extends one or more intelligence modules with domain-specific procedures, checklists, or output schemas. Where a protocol specifies stricter verification or format rules, it specializes the core without overriding safety or truthfulness.
3. **One core, zero to many compatible protocols:** Users deploy the single core package suited to their platform surface (`compact`, `extended`, or `operator`) and invoke only the specialized protocols relevant to the task.
4. **No assumed auto-loading:** On platforms without dynamic file retrieval or skill loading (e.g., plain Custom Instructions), users paste or attach a protocol manually. APEX must not pretend protocols auto-load where the host platform does not support it.
5. **Exact mapping deferred to Phase 4:** The mapping between the ten specialized protocols planned for `protocols/` and the ten conceptual modules above will be finalized during Phase 4 specification work, rather than prematurely hard-coded in Phase 0.

## 6. Benchmark and Validation Architecture (Planned)

APEX treats instruction quality as an **empirical engineering question**. The planned evaluation architecture lives under `evaluation/` and `tests/`:

```text
evaluation/
  datasets/    Versioned, reproducible task suites grouped by task class
               (e.g., ambiguous asks, evidence-sensitive QA, coding/review,
               long-context constraints, Operator safety scenarios).
  rubrics/     Task-specific scoring rubrics tied to requirement IDs and
               module behaviors — avoiding single generic "1-10" scores.
  baselines/   Recorded reference configurations and raw outputs
               (uninstructed baseline, prior APEX version, or minimal prompt).
  reports/     Reproducible comparison reports stating model version,
               platform settings, sample size, rubric version, evaluator
               method, observed regressions, and known limitations.

tests/         Automated checks for instruction packaging (e.g., character
               budgets, metadata/schema conformance) and evaluation scripts.

scripts/       Lightweight, dependency-minimal validation and utility tooling.
```

### Evaluation Flow (Planned — Phase 5 & Phase 6)

1. **Pin conditions:** Record exact model identifier (as exposed by the platform), interface/settings, date, instruction package commit/version, and dataset version.
2. **Run paired comparisons:** Evaluate baseline vs. candidate instruction package on identical tasks using documented prompts and controlled execution procedures.
3. **Score with task-specific rubrics:** Apply explicit pass/fail and graded criteria per task class (e.g., constraint adherence, hallucination/unsupported-claim count, appropriate uncertainty, clarification quality, action-safety compliance). Use human review and/or documented automated checks where feasible; flag LLM-as-judge bias explicitly.
4. **Inspect regressions, not just averages:** A gain on complex reasoning must not silently degrade brevity, safety, or latency on simple tasks.
5. **Publish honest reports:** Record negative results, inconclusive findings, variance, and sample-size limits alongside improvements. Do not cherry-pick examples.

### Current Status

- Phase 0 foundation is complete; `scripts/validate_repo.py`, `scripts/instruction_budget.py`, `scripts/instruction_lint.py`, the `scripts/apex_bench/` offline evaluation runner (`scripts/apex_bench_cli.py`), and unit tests in `tests/` exist (Python stdlib only).
- Pre-release drafts exist for `instructions/compact/` (`Compact v1.1`) and `instructions/extended/` (`Extended v1`), both pending manual live-UI verification and controlled empirical benchmarking.
- `APEX-Bench v1` infrastructure is implemented under `evaluation/datasets/` (180 synthetic cases, schema, manifest), `evaluation/rubrics/` (8 anchored dimensions + critical failures), `evaluation/baselines/` (condition definitions), and `evaluation/reports/` (report template). Zero live model outputs or empirical reports exist yet.
- `instructions/operator/`, `protocols/`, and `.github/workflows/` remain empty directories reserved for upcoming phases.

## 7. Platform Constraints

Instruction architecture must adapt to real host-platform boundaries rather than ignore them:

| Constraint Area | Practical Impact on APEX | Architectural Response |
| --- | --- | --- |
| **Character / token budgets** | Account-wide Custom Instructions enforce strict, **tier-dependent** character limits (historically 1,500 characters on entry tiers, with expanded limits such as 5,000 characters on certain paid tiers, and higher caps such as 8,000 characters in custom assistant/GPT configurations). Exact limits change over time and must be re-verified against live vendor documentation before each release. | Ship separate `compact/` and `extended/` packages with automated character-count checks added in Phases 1–2. Never assume one budget fits every tier. |
| **Instruction hierarchy** | Platform safety policies, developer messages, and system prompts outrank user Custom Instructions. | Never instruct models to ignore or override higher-priority instructions; design APEX to cooperate cleanly with the host hierarchy. |
| **Context window & attention dilution** | Long always-on instructions compete with task inputs and can lose salience on long conversations. | Keep core packages lean, structured, and minimally redundant; offload deep workflows to on-demand `protocols/`. |
| **Tool & permission availability** | Browsing, file inspection, code execution, memory, and computer-use actions vary by model, plan, workspace, and user approval settings. | Require conditional tool rules ("when available and authorized") and honest reporting when tools are unavailable or blocked. |
| **Operator / visual DOM execution** | Computer-use agents act via screenshots/DOM state on dynamic external sites containing untrusted text and potential prompt injections. | Isolate agentic execution guidance in `instructions/operator/` with explicit state checks, untrusted-data boundaries, and irreversible-action confirmation. |
| **Model generation variance** | Different models and updates follow phrasing, negative constraints, and structured formatting differently. | Test packages across target models where feasible; document observed incompatibilities in reports and version notes. |
| **Non-determinism** | Identical prompts and instructions can yield different outputs across runs due to sampling and silent platform updates. | Use multi-run checks when evaluating, record run dates/versions, and avoid brittle single-example claims. |

## Related Documents

- [VISION.md](VISION.md) — Mission, users, product boundaries, and long-term direction.
- [DESIGN_PRINCIPLES.md](DESIGN_PRINCIPLES.md) — The ten engineering rules enforced by this architecture.
- [REQUIREMENTS.md](REQUIREMENTS.md) — Traceable specifications (`FR-`, `NFR-`, `REL-`, `SEC-`, `TEST-`).
- [LIMITATIONS.md](LIMITATIONS.md) — Explicit non-guarantees and failure boundaries.
