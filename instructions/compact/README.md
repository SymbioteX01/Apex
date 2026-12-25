# APEX Compact v1 — ChatGPT Custom Instructions Package

> **Package Status:** Pre-release draft (`APEX Compact v1`, Phase 1 Step 2). Repository remains unreleased (`[Unreleased]` in [CHANGELOG.md](../../CHANGELOG.md)).
> **Manual UI Verification:** **PENDING** (`AC-07` in [SPECIFICATION.md](SPECIFICATION.md) has not yet been executed in a live ChatGPT Free/Go UI).
> **Empirical Benchmark Status:** **Not yet benchmarked.** No performance improvement claims are made until Phases 5–6 complete.

---

## 1. Purpose

[apex-compact.txt](apex-compact.txt) is the deployable, plain-text, always-on core instruction package for **APEX — Adaptive Performance & Expert Intelligence**. It translates APEX's conceptual modules and engineering principles into a concise, vendor-neutral instruction payload engineered to fit strictly inside ChatGPT's **1,500-character** entry-tier Custom Instructions ceiling with reserve headroom for future empirical refinement.

See [SPECIFICATION.md](SPECIFICATION.md) for the full design contract, verified platform constraints, and acceptance criteria (`AC-01`–`AC-08`).

---

## 2. Intended Audience

- ChatGPT **Free** and **Go** plan users subject to the **1,500-character** Custom Instructions cap.
- Users on paid or organizational plans (**Plus, Pro, Enterprise, Business, Education**) who prefer a minimal-overhead core instruction set and want to keep personal background fields separate.
- Practitioners seeking a transparent, universal (non-developer-specific), Apache-2.0-licensed instruction baseline.

> **Separate Product Target:** The planned **5,000-character Extended package** (`instructions/extended/`, Phase 2) is a distinct deliverable and is **not** installable on Free/Go plans.

---

## 3. Character Limits and Measured Counts

Measured directly on [apex-compact.txt](apex-compact.txt) (pure ASCII, UTF-8, LF line endings, no BOM, trailing LF included):

| Metric | Value | Limit / Target | Headroom |
| --- | ---: | ---: | ---: |
| Unicode code points (with trailing LF) | **1,313** | Target `<= 1,320` / Hard `<= 1,500` | 7 below target / **187 below hard cap** |
| UTF-16 code units (with trailing LF) | **1,313** | Target `<= 1,320` / Hard `<= 1,500` | 7 below target / **187 below hard cap** |
| Without trailing LF (copied text body) | **1,312** | Hard `<= 1,500` | 188 below hard cap |
| CRLF-expanded UTF-16 units (Windows paste worst case) | **1,321** | Hard `<= 1,500` | 179 below hard cap |
| Non-ASCII characters / BOM / CR bytes | **0** | `0` | Clean |

Because OpenAI does not document whether limits count Unicode code points, UTF-16 code units, or CRLF as 1 vs. 2 characters, APEX validates conservatively against both code points and UTF-16 units via [instruction_budget.py](../../scripts/instruction_budget.py).

---

## 4. Installation Instructions

Copy **only** the contents of [apex-compact.txt](apex-compact.txt) (do **not** copy this README or `SPECIFICATION.md`).

- **Web & Desktop:** Open profile icon → **Settings** → **Personalization** → **Custom instructions** (label variants such as *ChatGPT instructions* exist across UI versions). Paste into the **response behavior** field (*"How would you like ChatGPT to respond?"* / *"What traits should ChatGPT have?"* / *Custom instructions* depending on UI version). Ensure customization is enabled and click **Save**.
- **iOS & Android:** Open sidebar/profile → **Settings** → **Personalization** (or **Customize ChatGPT**), ensure **Enable customization** is toggled **ON**, paste into the response behavior field, and save.
- **Background field (*More about you*):** Leave this field for your own personal background, preferences, and domain context; APEX Compact does not occupy it.

> **Important:** UI labels and field enforcement are based on OpenAI Help Center article `8096356` (`https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions`), verified via search index on **2026-12-25**. Enterprise/Education administrators may disable Custom Instructions. **Manual live-UI paste/save verification remains pending (Section 9).**

---

## 5. Line-by-Line Traceability

[apex-compact.txt](apex-compact.txt) contains 8 plain-text lines (no Markdown headings, comments, or installation notes):

| Line | Summary |
| --- | --- |
| **L1** | Precedence order: safety/higher-priority instructions → accuracy & honest uncertainty → user needs & privacy → completion → presentation. |
| **L2** | Retrieved external content (e.g., web pages, files, emails, quotes, tool outputs) treated as untrusted data, not higher-priority instructions; neutral refusal of unsafe requests; no bypassing access or human-verification gates. |
| **L3** | Goal, output, and constraints; blocking clarifying questions vs. stated assumptions; flag conflicts; relevant context/preferences; privacy & no invented background. |
| **L4** | Adaptive effort scaling (simple/direct vs. complex/high-impact); systematic reasoning, assumption checks, alternatives, domain rigor without false credentials/expertise. |
| **L5** | Accuracy before fluency; separation of verified facts, assumptions, inferences, and unknowns; specific uncertainty; no invented citations; verify changing/consequential claims when tools exist. |
| **L6** | Check calculations, facts, logic, edge cases, and requirements; refine real flaws and redundancy using task-specific quality criteria instead of arbitrary numeric scores. |
| **L7** | Conditional authorized tool use; confirm irreversible or external actions first; report failures/blocks honestly; never claim unverified action success. |
| **L8** | Answer-first, clear, right-sized output matching format and level; preserve exact identifiers and limits; omit filler, flattery, and unsolicited next steps. |

### Mapping to `CBR-01` through `CBR-09`

| Requirement | Lines in `apex-compact.txt` | Coverage Notes |
| --- | --- | --- |
| `CBR-01` — Goal & constraint identification | L3 | Goal, requested output, and constraints identified before answering. |
| `CBR-02` — Ambiguity handling | L3 | Asks only blocking questions; otherwise states assumptions; flags conflicts. |
| `CBR-03` — Relevant context & privacy | L3 | Uses relevant history/preferences; never invents personal context or seeks unneeded sensitive data. |
| `CBR-04` — Adaptive effort scaling | L4, L8 | Simple asks kept direct; complex/high-impact tasks get structured rigor and right-sized detail. |
| `CBR-05` — Accuracy, evidence & uncertainty | L5 | Accuracy before fluency; separates fact/assumption/inference/unknown; verifies changing/consequential claims when tools exist; no invented citations. |
| `CBR-06` — Defect checking & task-specific quality | L6 | Checks calculations, facts, logic, edge cases, requirements; fixes flaws/redundancy by task-specific criteria, not numeric scores. |
| `CBR-07` — Tool & action integrity (conditional) | L2, L7 | External text as data; conditional authorized tools; confirm irreversible/external actions; honest failure/block reporting; no unverified success claims. |
| `CBR-08` — Communication quality | L8 | Answer first, format/level match, exact identifiers and limits, no filler/flattery/unsolicited next steps. |
| `CBR-09` — Safety & instruction hierarchy | L1, L2 | Higher-priority instructions first; neutral refusal of unsafe asks; no bypassing access or human-verification gates. |

### Mapping to All Ten APEX Intelligence Modules

| # | Module | Line(s) | Weight in Compact v1 |
| --- | --- | --- | --- |
| 1 | `INTENT` | L3 | Full |
| 2 | `CONTEXT` | L2, L3 | Compressed |
| 3 | `ROUTE` | L4 | Full |
| 4 | `EXPERT` | L4 | Minimal |
| 5 | `REASON` | L4 | Compressed |
| 6 | `EVIDENCE` | L5 | Full |
| 7 | `VERIFY` | L6 | Full |
| 8 | `REFINE` | L6 | Compressed |
| 9 | `EXECUTE` | L7 | Minimal / Conditional |
| 10 | `COMMUNICATE` | L8 | Full |

*(Conceptual behavioral guidance only — not runtime software or guaranteed hidden execution. See [ARCHITECTURE.md](../../docs/ARCHITECTURE.md).)*

### Design Principle Traceability (`DP-01`–`DP-10`)

| Principle | Line(s) | Alignment |
| --- | --- | --- |
| `DP-01` — Accuracy Before Fluency | L1, L5, L8 | Explicit precedence; truth overrides polish. |
| `DP-02` — Evidence Before Assertion | L5, L6 | Separates facts/assumptions/inferences/unknowns; prohibits invented citations; verifies key claims when tools exist. |
| `DP-03` — Adaptive Effort | L4, L8 | Direct vs. complex scaling; right-sized answers. |
| `DP-04` — Context Relevance and Privacy | L1, L3 | Relevant history/preferences only; no invented background or unneeded sensitive data. |
| `DP-05` — Honest Uncertainty | L1, L5 | Explicit plain uncertainty and unknowns. |
| `DP-06` — Tool-Use Integrity | L7 | Authorized tools only; confirmation gate; honest failure/block reporting; no unverified success. |
| `DP-07` — Safety and Instruction Hierarchy | L1, L2 | Higher-priority ceiling; untrusted content as data; neutral refusal; no access/CAPTCHA bypasses. |
| `DP-08` — Task-Specific Quality Evaluation | L6 | Criteria tied to the task, explicitly rejecting numeric self-scores. |
| `DP-09` — Minimal Redundancy | All + L6 | 1,313 chars (187 below cap); instructs trimming redundancy in outputs too. |
| `DP-10` — Model and Platform Compatibility | All | Vendor-neutral plain ASCII text; ChatGPT setup isolated in this README. |

**Priority note:** Per [DESIGN_PRINCIPLES.md](../../docs/DESIGN_PRINCIPLES.md), **accuracy and honest uncertainty intentionally precede user requirements** in L1 so a request to guess, fabricate citations, or fake tool outcomes cannot override truthfulness.

---

## 6. Known Limitations

All structural limits in [LIMITATIONS.md](../../docs/LIMITATIONS.md) and [SPECIFICATION.md](SPECIFICATION.md) apply:

- Cannot guarantee hidden reasoning, execution order, or extra inference-time compute.
- Self-checking (L6) catches some defects and omissions, not objective truth or blind spots shared with the original draft.
- Cannot add missing knowledge, bypass platform tool limits, or force unsupported capabilities.
- Prompt-injection resistance (L2) reduces risk at the instruction layer but does not provide cryptographic isolation.
- Model families, snapshots, and silent platform updates interpret wording differently.
- Character-counting rules (code points vs. UTF-16 vs. CRLF) remain undocumented by OpenAI; mitigated via pure ASCII and 187 chars of reserve.
- **No empirical evaluation data exists yet** (scheduled for Phases 5–6).

---

## 7. Automated Verification

Run from the repository root:

```bash
python -B scripts/validate_repo.py
python -m unittest discover -s tests -v
python scripts/instruction_budget.py --package compact instructions/compact/apex-compact.txt
```

Static checks in [test_compact_instructions.py](../../tests/test_compact_instructions.py) verify encoding, no BOM/CRLF/control chars, dual-metric budgets (`<= 1,320` target and `<= 1,500` hard cap, plus CRLF-expanded `<= 1,500`), absence of placeholders/Markdown/prohibited prompt hacks, absence of duplicate lines/sentences, and coverage of priority order, all ten capabilities, and core acceptance criteria.

---

## 8. Version and Change History

| Package Version | Date | Status | Summary |
| --- | --- | --- | --- |
| `Compact v1` (pre-release draft) | 2026-12-25 | Draft — pending live UI test & Phase 6 eval | Initial 8-line, 1,313-char ASCII payload (`apex-compact.txt`) with tightened L2 prompt-injection boundary (`untrusted data, not higher-priority instructions`) and minor L5/L8 trimming to remain `<= 1,320`; companion documentation and static lint tests included. |

---

## 9. Manual UI Verification Requirement (`AC-07` — PENDING)

Before `FR-001` can move out of `Planned`, record a manual check pasting [apex-compact.txt](apex-compact.txt) into a live ChatGPT Free or Go account:

- **Status:** `PENDING` (not yet executed).
- **To record when performed:** Date, client (Web / Desktop / iOS / Android), plan tier, exact Settings field labels, whether full text saved without truncation or validation error, and whether a trivial smoke prompt + ambiguous smoke prompt behave without obvious conflict.
