# APEX Limitations

> **Status:** Initial Phase 0 baseline, updated for pre-release package status. Honest disclosure of technical, methodological, and platform limits is a core design commitment of APEX (`DP-05`, `DP-08`).

APEX is an **instruction-engineering framework**, not a new model, inference engine, verifier, or security sandbox. The limitations below apply structurally to every planned instruction package and protocol, regardless of phrasing quality.

## 1. Custom Instructions Cannot Guarantee Hidden Reasoning

Instructions can encourage structured decomposition, explicit checks, and careful trade-off analysis, but they **cannot**:

- Force a model to run a guaranteed internal chain of thought or allocate extra inference-time compute beyond what the host model and platform settings provide.
- Inspect, audit, or verify hidden reasoning tokens (where a model uses them).
- Prevent a model from skipping conceptual modules (`REASON`, `VERIFY`, `REFINE`) under long context, high ambiguity, or competing prompt pressure.
- Guarantee deterministic execution order across the ten conceptual modules in [ARCHITECTURE.md](ARCHITECTURE.md).

Consequently, APEX describes its modules as **conceptual behavioral guidance**, never as guaranteed hidden cognitive processes.

## 2. Self-Scoring Is Not Objective Proof of Accuracy

Asking an AI assistant to "critique your answer" or "score yourself 1–10" can occasionally catch surface-level omissions, formatting defects, or contradictions, **but it is not objective verification**:

- Models frequently exhibit **overconfidence and self-bias**, assigning high scores to fluent yet factually wrong responses.
- Self-review shares the same training blind spots, stale knowledge, and reasoning errors that produced the original draft.
- Without external ground truth — tests, compilers, authoritative sources, primary documents, calculations, or human domain review — a high self-score provides no mathematical proof of correctness.
- Similarly, LLM-as-judge evaluations in future benchmarks are useful proxies for scalable triage, not infallible replacements for deterministic checks and human review (see `TEST-005` in [REQUIREMENTS.md](REQUIREMENTS.md)).

## 3. Instructions Cannot Create Unavailable Model Capabilities

Prompt and instruction engineering can improve **utilization** of existing capabilities; it cannot manufacture capabilities a model lacks:

- Instructions cannot eliminate factual hallucinations at zero cost, add missing training knowledge, or reliably supply post-cutoff facts without search/retrieval tools.
- Instructions cannot make a model run arbitrary code, compute exact high-precision arithmetic reliably in free text, parse unreadable media, or exceed context-window limits.
- Instructions cannot turn a lightweight model into a frontier reasoning model simply by using assertive wording or expert personas.
- When a task demands capability beyond what is available in the session, honest behavior requires disclosing the gap rather than simulating competence.

## 4. Tool Access Depends on Platform and Permissions

APEX instructions do not grant, expand, or bypass tool access:

- Availability of web search, code execution, file I/O, browser automation, memory, or third-party connectors depends entirely on the host platform, user account tier, workspace configuration, and explicit user/admin permissions.
- In Operator or agentic environments, sites may be unreachable, authenticated, rate-limited, paywalled, or protected by human-verification gates (CAPTCHAs/anti-bot checks). Instructions cannot authorize or enable bypassing those boundaries (`SEC-006`).
- Higher-priority platform safety policies, system prompts, and developer directives always outrank user Custom Instructions (`DP-07`, `SEC-001`).

## 5. Different Models and Updates Interpret Instructions Differently

Instruction compliance is not portable with 100% uniformity:

- Different model families — and even snapshots within the same family — respond differently to negative constraints ("do not..."), rule density, Markdown structure, and terse vs. elaborated phrasing.
- Silent provider updates to base models, hidden system prompts, routing layers, or UI character caps can alter APEX behavior without any change to this repository.
- Platform-level character limits are tier-dependent and subject to change over time; a package sized for one tier may be rejected or truncated on another.
- Therefore, APEX must be versioned, periodically re-tested against current model/platform behavior, and stripped of brittle folklore rather than assumed universally optimal.

## 6. Benchmark Improvements Require Empirical Evidence

Well-written architecture docs and plausible instructions do **not** constitute evidence of improvement:

- Although pre-release `Compact v1.1` and `Extended v1` instruction packages now exist (pending live UI verification), APEX has **zero** completed controlled benchmark datasets, baseline runs, or empirical evaluation reports. Five informal manual comparisons of Compact v1 against baseline did not demonstrate a decisive overall advantage. No performance gain, error-reduction percentage, or superiority claim is valid today.
- Even after Phase 5–6 evaluations run, small task suites, single-run sampling, narrow domain coverage, or evaluator bias can produce misleading gains or hide regressions (such as added latency, verbosity, unnecessary refusals, or over-cautious clarifying questions).
- An instruction change that helps one task class (e.g., complex technical debugging) can degrade another (e.g., concise factual Q&A).
- Only reproducible, paired comparisons against explicit baselines — including negative results, variance notes, and task-level regressions — count as empirical support (`REL-003`–`REL-005`, `TEST-004`–`TEST-006`).

## 7. Security and Prompt-Injection Limits

Clear instruction design **reduces** exposure to prompt injection and unsafe actions, but it **cannot eliminate** them:

- Text-level instructions cannot provide cryptographic isolation between trusted instructions and untrusted external content (web pages, emails, files, tool outputs).
- In autonomous or Operator-style workflows, instruction guardrails complement — and never replace — host-level sandboxing, least-privilege permissions, network controls, and human confirmation of irreversible actions.
- Users remain responsible for reviewing high-stakes outputs and approving sensitive external actions.

## Related Documents

- [VISION.md](VISION.md) — Product scope and out-of-scope boundaries.
- [ARCHITECTURE.md](ARCHITECTURE.md) — Conceptual vs. executable distinction and platform constraints.
- [DESIGN_PRINCIPLES.md](DESIGN_PRINCIPLES.md) — Principles designed around these limitations.
- [REQUIREMENTS.md](REQUIREMENTS.md) — Traceable reliability, security, and empirical evaluation gates.
- [SECURITY.md](../SECURITY.md) — Reporting unsafe instruction behavior or vulnerabilities.
