# Security Policy

> **Status:** Pre-release (`Compact v1.1` and `Extended v1` drafts implemented; live UI verification pending; no formal release yet). Phase 0 is complete, empirical performance superiority is not established, and Phase 3 has not started. This policy establishes disclosure norms ahead of public release.

## Supported Versions

No version of APEX has been released yet. Security and safety reports are accepted against the current development branch (`feat/extended-v1` / `main` pre-release).

| Version | Supported | Notes |
| --- | --- | --- |
| Unreleased (pre-release drafts: `Compact v1.1`, `Extended v1`) | Yes | Active development; live UI verification pending; no formal release yet. |
| Released versions (`v0.1.0+`) | Planned | Support policy will be updated upon first release. |

## Scope: What Counts as a Security or Safety Issue in APEX

Because APEX is an instruction-engineering framework rather than a hosted service, relevant reports include:

- **Instruction-hierarchy bypasses (`SEC-001`):** Rules in any instruction package or protocol that weaken, override, or conflict with platform safety policies, developer messages, or user permissions.
- **Prompt-injection weaknesses (`SEC-002`):** Wording in `instructions/` (especially `instructions/operator/`) or `protocols/` that makes an agent meaningfully more vulnerable to untrusted external content hijacking goals or leaking sensitive data.
- **Unsafe Operator guidance (`SEC-003`, `SEC-006`):** Missing confirmation gates before irreversible/external actions, or language encouraging bypassing authentication, paywalls, access controls, sandboxes, or CAPTCHAs/anti-bot gates.
- **Credential or secret exposure (`SEC-004`):** API keys, tokens, passwords, private certificates, or session cookies committed anywhere in repository history, datasets, logs, or docs.
- **Privacy or licensing violations (`SEC-005`, `NFR-008`):** Unanonymized PII, confidential third-party data, leaked proprietary prompts, or license-incompatible material.
- **Tooling vulnerabilities:** Bugs in `scripts/` (or future evaluation harnesses in `tests/` / `.github/workflows/`) enabling path traversal, unsafe deserialization, arbitrary code execution, or untrusted command injection.

### Out of Scope

- General capability limitations inherent to underlying AI models (see [docs/LIMITATIONS.md](docs/LIMITATIONS.md)).
- Vulnerabilities in third-party host platforms (OpenAI, GitHub, Python, etc.) — report those directly to the respective vendor.
- Normal stylistic disagreements or feature requests (use standard issues/PRs instead).

## How to Report a Vulnerability

1. **Do not** disclose exploitable details, credentials, or sensitive data in a public issue, pull request, or discussion.
2. When this repository is published on a hosting platform (e.g., GitHub), report privately using the platform's **Private Vulnerability Reporting** feature (Security tab → *Report a vulnerability*) or via the maintainer contact configured at publication time:
   - **Maintainer Security Contact:** `[Configure before public repository launch — do not commit personal contact details without owner approval]`
3. Include enough detail to reproduce and assess impact:
   - Affected file path(s) and commit hash / branch.
   - Issue category (e.g., credential leak, Operator confirmation gap, prompt-injection regression, script vulnerability).
   - Minimal synthetic reproduction steps or proof-of-concept (never include real user data or active third-party exploits).
   - Suggested remediation, if known.

## Response Expectations

As a community-maintained open-source foundation (pre-release), response timelines are best-effort and will be formalized prior to `v1.0.0`:

- Maintainers aim to acknowledge valid private reports promptly and confirm whether the report is in scope.
- Confirmed credential exposures should be rotated immediately by the affected owner before history remediation.
- Confirmed instruction safety defects will be tracked privately until patched, then documented transparently in `CHANGELOG.md` and release notes once fixed.
- Please avoid public disclosure until a fix or mitigation is ready, unless an active credential leak requires urgent warning.

## Safe Harbor Note for Testing

Only test APEX instructions and scripts against your own local repository copies, synthetic datasets, and authorized accounts. Never probe third-party services, bypass authentication or human-verification gates, or test exploits on external sites without explicit authorization.
