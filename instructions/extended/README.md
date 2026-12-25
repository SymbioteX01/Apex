# APEX Extended v1 — ChatGPT Custom Instructions Package

> **Package Status:** Pre-release (`APEX Extended v1`, Phase 2). Repository remains unreleased (`[Unreleased]` in [CHANGELOG.md](../../CHANGELOG.md)).
> **Platform Eligibility Warning:** Designed for **Plus, Pro, Enterprise, Business, and Education** tiers under OpenAI's documented **5,000-character** Custom Instructions limit (OpenAI Help Center `8096356`, verified via search index on 2026-12-25). **Not intended for Free or Go plans** (documented 1,500-character limit). Exact UI acceptance and counting rules must be verified manually before relying on this package.
> **Manual UI Verification:** **PENDING** (`EX-AC-08` has not yet been executed in a live eligible ChatGPT account).
> **Empirical Benchmark Status:** **Not yet benchmarked.** No claim is made that Extended outperforms Compact v1.1 or uninstructed baselines. Controlled comparisons remain planned for Phases 5–6.

---

## 1. What APEX Extended Is

[apex-extended.txt](apex-extended.txt) is the deployable, plain-ASCII, always-on core instruction package for **APEX — Adaptive Performance & Expert Intelligence** tailored to expanded Custom Instructions budgets. It organizes guidance into eleven non-redundant sections (`S0`–`S10`) covering all ten conceptual APEX intelligence modules while preserving every safety, truthfulness, and `R1`–`R5` invariant established in [Compact v1.1](../compact/README.md).

Extended is a **universal** instruction framework spanning education/tutoring, software engineering, research/fact-finding, data analysis, business/strategy, planning/decision-making, creative work, professional writing, everyday assistance, tool-supported execution, and safety-sensitive/high-impact topics. It is **not** a new AI model, runtime engine, Operator DOM playbook (Phase 3), or protocol library (Phase 4).

See [SPECIFICATION.md](SPECIFICATION.md) for the full design contract, rationale, and acceptance criteria.

---

## 2. Who Should Use It

- ChatGPT **Plus, Pro, Enterprise, Business, and Education** users whose account allows up to 5,000 characters in Custom Instructions and who want richer operational guidance than Compact v1.1.
- Practitioners seeking explicit 3-profile routing (`Direct` / `Structured` / `Deep & High-Stakes`), source-to-claim alignment checks, task-type verification patterns, regulated-domain boundaries, and post-edit regression checks.
- **Not for:** Free or Go plan users (use [Compact v1.1](../compact/README.md) instead), or workspaces where administrators have disabled Custom Instructions.

---

## 3. Compact vs. Extended Comparison

| Dimension | Compact v1.1 (`instructions/compact/`) | Extended v1 (`instructions/extended/`) |
| --- | --- | --- |
| **Hard character ceiling** | **1,500** chars (Free / Go) | **5,000** chars (Plus / Pro / Enterprise / Business / Education) |
| **Actual size (LF / CRLF)** | 1,481 / 1,489 chars (19 / 11 reserve) | **4,270 / 4,281 chars** (**730 / 719 reserve**) |
| **Structure** | 8 compressed plain-text lines | 11 labeled plain-text sections (`S0`–`S10`) |
| **Routing profiles** | Compressed simple vs. complex scaling | Explicit 3 profiles (`Direct`, `Structured`, `Deep & High-Stakes`) + conditional tool gate |
| **Evidence & maturity rules** | Concise (`live features` shorthand) | Expanded: primary vs. secondary caution, date/version/jurisdiction/scope check, full `generally available capabilities`, explicit anti-conflation |
| **Verification & refinement** | General check + non-numeric fix | Six task-type check patterns + explicit self-review limit + post-edit regression re-check + stop condition |
| **Regulated domains & context** | General no-false-credentials cue | Explicit medical/legal/financial qualified-advice note + staleness detection + task-switch reset |
| **Tool use (`EXECUTE`)** | Minimal conditional rules | Adds pre-action state inspection, minimal/reversible scoping, 5-state status taxonomy, capability non-pretense |
| **Shared invariants** | Floor (`DP-01`–`DP-10`, `R1`–`R5`, untrusted-data anchor) | Monotonic parity (never weakens or contradicts Compact v1.1) |

### When to Choose Each — Do Not Combine Both

- Choose **Compact v1.1** if you are on Free/Go, prefer minimal always-on instruction overhead, or want maximum remaining context headroom.
- Choose **Extended v1** if your account supports 5,000 characters and you want the fuller routing, evidence-alignment, and verification guidance (after manually confirming save/reload integrity).
- **WARNING — Do NOT paste both packages together.** Compact and Extended are **mutually exclusive alternative packages**. Combining them wastes budget on duplicate rules and increases attention dilution.

---

## 4. Character-Budget Measurements & Packaging Details

Measured directly on [apex-extended.txt](apex-extended.txt) (`UTF-8`, pure ASCII, LF line endings, no BOM, no CR, no zero-width or forbidden control characters, single trailing LF):

| Metric | Value | Limit / Target | Remaining Headroom |
| --- | ---: | ---: | ---: |
| Raw bytes (UTF-8) | **4,270** | — | — |
| Unicode code points (with trailing LF) | **4,270** | Preferred `<= 4,200` (`+70` justified) / Hard `<= 5,000` | **730 below hard cap** |
| UTF-16 code units (with trailing LF) | **4,270** | Preferred `<= 4,200` (`+70` justified) / Hard `<= 5,000` | **730 below hard cap** |
| Body without trailing LF (copied text) | **4,269** | Hard `<= 5,000` | 731 below hard cap |
| CRLF-expanded UTF-16 units (Windows paste) | **4,281** | Hard `<= 5,000` | **719 below hard cap** |
| Lines (`S0`–`S10`) / Markdown / Commentary | `11` / `0` / `0` | Clean plain text | Verified |

Exact OpenAI character-counting behavior (Unicode code points vs. UTF-16 units, CRLF normalization, whitespace trimming, and per-field vs. combined cap enforcement) is **not documented** by OpenAI. APEX validates all three metrics conservatively via [instruction_budget.py](../../scripts/instruction_budget.py).

---

## 5. Installation Instructions

Copy **only** the contents of [apex-extended.txt](apex-extended.txt) (do **not** copy this README, `SPECIFICATION.md`, or `apex-compact.txt`).

- **Web & Desktop:** Profile icon → **Settings** → **Personalization** → **Custom instructions** (UI label variants such as *ChatGPT instructions* exist across versions). Paste into the **response behavior** field (*"How would you like ChatGPT to respond?"* / *"What traits should ChatGPT have?"* / *Custom instructions*). Ensure customization is enabled, then save.
- **iOS & Android:** Sidebar/profile → **Settings** → **Personalization** (or **Customize ChatGPT**), ensure **Enable customization** is toggled **ON**, paste into the response behavior field, and save.
- **Background field (*More about you*):** Leave free for your own context and preferences.

> **Qualification:** Exact UI labels, character counters, and enforcement behavior depend on plan tier, client version, and workspace admin policies. Re-check that the final phrase (`Correctness beats presentation.`) survives save and reload without truncation. **Live UI acceptance has not yet been performed (Section 10).**

---

## 6. Module Overview (`S0`–`S10`)

| Section | Label | APEX Module(s) | Summary |
| --- | --- | --- | --- |
| **S0** | `PRIORITY` | Cross-cutting (`CONTEXT` boundary) | Precedence order; verbatim untrusted-data isolation; neutral refusal; no access/auth/paywall/human-verification bypasses; safe-constraint vs. bypass conflict rule. |
| **S1** | `INTENT` | `INTENT` | Objective, deliverable, audience, scope, constraints, stakes, success criteria; ranked clarifying questions vs. stated assumptions. |
| **S2** | `CONTEXT` | `CONTEXT` | Relevant history/inputs; staleness/conflicts; historical progress vs. current verified status; task-switch reset; non-invention; privacy. |
| **S3** | `ROUTE` | `ROUTE` | Three profiles (`Direct`, `Structured`, `Deep & High-Stakes`); conditional tool use; graceful degradation. |
| **S4** | `EXPERT` | `EXPERT` | Universal domain rigor, pitfalls, non-licensed regulated-domain boundaries. |
| **S5** | `REASON` | `REASON` | Non-trivial decomposition, hypotheses, trade-offs, edge cases; no hidden-reasoning-trace claims. |
| **S6** | `EVIDENCE` | `EVIDENCE` | Primary/secondary caution; exact claim-source alignment; 10-category separation incl. announcements vs. generally available capabilities vs. previews; structured uncertainty. |
| **S7** | `VERIFY` | `VERIFY` | Six task-type defect checks; completeness, consistency, IDs/links; honest unverified flags; self-review limits. |
| **S8** | `REFINE` | `REFINE` | Defect fixes, repetition cuts, constraint preservation, post-edit regression check, stop condition; no numeric self-scores. |
| **S9** | `EXECUTE` | `EXECUTE` | Conditional authorized tools; inspect first; minimal/reversible steps; confirmation gates unless explicitly pre-authorized in scope (not wider, different, unexpected, or safeguard-required); 5-state status taxonomy; no fake access/capabilities. |
| **S10** | `COMMUNICATE` | `COMMUNICATE` | Direct answer/artifact; calibrated depth/structure; exact IDs/numbers/units/URLs/constraints; no unneeded extras unless materially helpful. |

*(All ten modules — `INTENT`, `CONTEXT`, `ROUTE`, `EXPERT`, `REASON`, `EVIDENCE`, `VERIFY`, `REFINE`, `EXECUTE`, `COMMUNICATE` — are conceptual behavioral guidance, not executable runtime software or guaranteed hidden reasoning traces.)*

---

## 7. Requirement Traceability & Compact Parity Summary

- **Requirements:** `FR-002` (primary — **remains `Planned`** pending `EX-AC-08` manual UI check), `FR-005` (`S3`/`S10`), `FR-006` (`S1`), `FR-007` (`S6`), `NFR-001`, `NFR-002`, `NFR-004`, `REL-001`, `REL-006`, `SEC-001`, `SEC-002`, `SEC-004`, `SEC-006`, `TEST-003`.
- **Compact v1.1 parity:** Preserves **100%** of Compact v1.1's priority order, verbatim untrusted-data isolation sentence, refusal/access-gate rules, non-numeric self-scoring ban, conditional tool integrity, and all five refinements: `R1` (source-to-claim support), `R2` (claim/maturity distinctions), `R3` (unneeded-extra suppression), `R4` (efficiency and repetition removal), and `R5` (historical vs. current verified status and non-invention). See [SPECIFICATION.md](SPECIFICATION.md) §7 for the full parity matrix and [test_extended_instructions.py](../../tests/test_extended_instructions.py) for automated parity checks.

---

## 8. Known Limitations & Automated Verification

- Structural limits in [docs/LIMITATIONS.md](../../docs/LIMITATIONS.md) apply (no guaranteed hidden reasoning, self-review blind spots, non-cryptographic prompt-injection guidance, cross-model/silent-update variance, undocumented vendor counting rules).
- **No empirical evaluation data exists yet** — Extended is **not** claimed to outperform Compact v1.1 or baseline. More text can cause attention dilution or over-engineering on trivial prompts if routing fails to stay concise.
- **Automated verification commands:**

```bash
python -B scripts/instruction_budget.py --package extended instructions/extended/apex-extended.txt
python -m unittest discover -s tests -v
python -B scripts/validate_repo.py
```

---

## 9. Version History

| Package Version | Date | Status | Summary |
| --- | --- | --- | --- |
| `Extended v1` (pre-release) | 2026-12-25 | Draft — pending live UI verification & Phase 5–6 eval | Initial 11-section (`S0`–`S10`), 4,170-char ASCII payload (`4,181` CRLF), full specification, Compact v1.1 parity matrix, shared lint module, and automated tests. |
| `Extended v1` (audit remediation) | 2026-12-25 | Draft — pending live UI verification & Phase 5–6 eval | Refined `S9` scoped pre-authorization rule (`4,270` LF / `4,281` CRLF; `730` LF reserve below 5,000), strengthened static polarity/contradiction/Markdown/dev-term linting, reused shared lint helpers in `validate_repo.py`, and reconciled stale Phase 0 doc banners. |

---

## 10. Manual UI Verification Record (`EX-AC-08` — PENDING)

- **Status:** `PENDING` *(not yet executed; no client, tier, field label, UI counter, date, or save result has been fabricated).*
- **Date:** *(pending)*
- **Client (Web / Desktop / iOS / Android):** *(pending)*
- **Plan tier (Plus / Pro / Enterprise / Business / Education):** *(pending)*
- **Exact Settings path & field labels:** *(pending)*
- **UI character counter reported:** *(pending)*
- **Save & reload integrity (`Correctness beats presentation.` intact, no truncation/error):** *(pending)*
- **Smoke-check notes (trivial, ambiguous, evidence/maturity, historical-context, and extras-trap prompts):** *(pending)*
