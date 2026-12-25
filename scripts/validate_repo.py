#!/usr/bin/env python3
"""Offline repository integrity validator for APEX (Phase 0 foundation).

Uses only the Python standard library (Python 3.10+). Checks:
1. Required directory structure and files.
2. Absence of empty (0-byte) or unnecessary placeholder files.
3. Valid UTF-8 encoding and basic secret-pattern hygiene.
4. Relative Markdown links and optional #anchor fragments.
5. Requirement ID format, uniqueness, continuity, summary counts, and cross-file references.
6. Cross-file consistency (ten intelligence modules, eight roadmap phases, changelog, status).
7. Apache License 2.0 structural completeness.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote

try:
    from scripts.apex_bench.conditions import load_conditions
    from scripts.apex_bench.schema import load_and_validate_dataset, load_and_validate_rubric
    from scripts.instruction_budget import COMPACT_CHAR_LIMIT, EXTENDED_CHAR_LIMIT
    from scripts.instruction_lint import (
        check_common_payload_bytes,
        check_priority_order,
        check_shared_invariants,
    )
except ImportError:
    from apex_bench.conditions import load_conditions
    from apex_bench.schema import load_and_validate_dataset, load_and_validate_rubric
    from instruction_budget import COMPACT_CHAR_LIMIT, EXTENDED_CHAR_LIMIT
    from instruction_lint import (
        check_common_payload_bytes,
        check_priority_order,
        check_shared_invariants,
    )

REQUIRED_DIRS: tuple[str, ...] = (
    "docs",
    "instructions",
    "instructions/compact",
    "instructions/extended",
    "instructions/operator",
    "protocols",
    "evaluation",
    "evaluation/rubrics",
    "evaluation/datasets",
    "evaluation/baselines",
    "evaluation/reports",
    "tests",
    "scripts",
    ".github",
    ".github/workflows",
)

REQUIRED_FILES: tuple[str, ...] = (
    "README.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "ROADMAP.md",
    ".gitignore",
    "docs/VISION.md",
    "docs/ARCHITECTURE.md",
    "docs/DESIGN_PRINCIPLES.md",
    "docs/LIMITATIONS.md",
    "docs/REQUIREMENTS.md",
    "docs/APEX_BENCH.md",
    "instructions/compact/SPECIFICATION.md",
    "instructions/compact/README.md",
    "instructions/compact/apex-compact.txt",
    "instructions/extended/SPECIFICATION.md",
    "instructions/extended/README.md",
    "instructions/extended/apex-extended.txt",
    "evaluation/datasets/apex-bench-v1.schema.json",
    "evaluation/datasets/apex-bench-v1.metadata.json",
    "evaluation/datasets/apex-bench-v1.jsonl",
    "evaluation/rubrics/apex-bench-v1.json",
    "evaluation/rubrics/RUBRIC.md",
    "evaluation/baselines/conditions.json",
    "evaluation/baselines/README.md",
    "evaluation/reports/report-template.md",
    "scripts/validate_repo.py",
    "scripts/instruction_budget.py",
    "scripts/instruction_lint.py",
    "scripts/apex_bench_cli.py",
    "scripts/apex_bench/__init__.py",
    "scripts/apex_bench/models.py",
    "scripts/apex_bench/schema.py",
    "scripts/apex_bench/conditions.py",
    "scripts/apex_bench/deterministic.py",
    "scripts/apex_bench/session.py",
    "scripts/apex_bench/blinding.py",
    "scripts/apex_bench/io_utils.py",
    "scripts/apex_bench/stats.py",
    "scripts/apex_bench/analysis.py",
    "scripts/apex_bench/cli.py",
    "tests/test_instruction_budget.py",
    "tests/test_compact_instructions.py",
    "tests/test_extended_instructions.py",
    "tests/test_apex_bench.py",
)

# Directories intentionally empty in Phase 0; reject placeholder files such as .gitkeep.
PLACEHOLDER_NAMES: frozenset[str] = frozenset({".gitkeep", ".keep", "placeholder", "PLACEHOLDER"})

INTELLIGENCE_MODULES: tuple[str, ...] = (
    "INTENT",
    "CONTEXT",
    "ROUTE",
    "EXPERT",
    "REASON",
    "EVIDENCE",
    "VERIFY",
    "REFINE",
    "EXECUTE",
    "COMMUNICATE",
)

REQ_PREFIXES: tuple[str, ...] = ("FR", "NFR", "REL", "SEC", "TEST")
REQ_ID_RE = re.compile(r"\b(FR|NFR|REL|SEC|TEST)-(\d{3})\b")
REQ_ROW_RE = re.compile(
    r"^\|\s*`((?:FR|NFR|REL|SEC|TEST)-\d{3})`\s*\|[^|]+\|[^|]+\|[^|]+\|\s*([^|]+?)\s*\|",
    re.MULTILINE,
)
SUMMARY_ROW_RE = re.compile(
    r"^\|\s*[^|]*`\b(FR|NFR|REL|SEC|TEST)-001`[^|]*\|\s*(\d+)\s*\|\s*(\d+)\b[^|]*\|\s*(\d+)\b[^|]*\|\s*(\d+)\s*\|$",
    re.MULTILINE,
)

MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS access key pattern", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Generic sk- API key pattern", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b")),
    ("Private key header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("GitHub token pattern", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
)

APACHE_REQUIRED_MARKERS: tuple[str, ...] = (
    "Apache License",
    "Version 2.0, January 2004",
    "http://www.apache.org/licenses/",
    "1. Definitions.",
    "2. Grant of Copyright License.",
    "3. Grant of Patent License.",
    "4. Redistribution.",
    "5. Submission of Contributions.",
    "6. Trademarks.",
    "7. Disclaimer of Warranty.",
    "8. Limitation of Liability.",
    "9. Accepting Warranty or Additional Liability.",
    "END OF TERMS AND CONDITIONS",
    "APPENDIX: How to apply the Apache License to your work.",
    "Licensed under the Apache License, Version 2.0",
)


def strip_fenced_blocks(text: str) -> list[tuple[int, str]]:
    """Return (1-based line_no, line) pairs outside fenced code blocks."""
    result: list[tuple[int, str]] = []
    fence_char: str | None = None
    fence_len = 0

    for idx, line in enumerate(text.splitlines(), start=1):
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence_char is None:
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and line.strip() == marker:
                fence_char = None
                fence_len = 0
                continue
        if fence_char is None:
            result.append((idx, line))
    return result


def strip_inline_code(line: str) -> str:
    """Remove backtick-delimited inline code spans from a single Markdown line."""
    return re.sub(r"`[^`]*`", "", line)


def github_slug(heading: str) -> str:
    """Approximate GitHub-style anchor slug generation for a Markdown heading."""
    # Remove inline links [text](url) -> text and strip backticks/emphasis markers.
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
    cleaned = cleaned.replace("`", "").replace("*", "").replace("_", "")
    cleaned = cleaned.strip().lower()
    cleaned = re.sub(r"[^\w\s-]", "", cleaned, flags=re.UNICODE)
    cleaned = re.sub(r"\s+", "-", cleaned)
    return cleaned


def extract_anchors(text: str) -> set[str]:
    """Collect heading anchor slugs outside fenced code blocks."""
    anchors: set[str] = set()
    counts: Counter[str] = Counter()
    for _, line in strip_fenced_blocks(text):
        match = HEADING_RE.match(line)
        if not match:
            continue
        base = github_slug(match.group(2))
        if not base:
            continue
        seen = counts[base]
        counts[base] += 1
        anchors.add(base if seen == 0 else f"{base}-{seen}")
    return anchors


def iter_repo_files(root: Path) -> Iterable[Path]:
    """Yield files in repository excluding .git and __pycache__ directories."""
    for path in sorted(root.rglob("*")):
        parts = set(path.relative_to(root).parts)
        if ".git" in parts or "__pycache__" in parts:
            continue
        if path.is_file():
            yield path


def check_structure(root: Path, errors: list[str]) -> None:
    for rel in REQUIRED_DIRS:
        target = root / rel
        if not target.is_dir():
            errors.append(f"[structure] Missing required directory: {rel}/")

    for rel in REQUIRED_FILES:
        target = root / rel
        if not target.is_file():
            errors.append(f"[structure] Missing required file: {rel}")
        elif target.stat().st_size == 0:
            errors.append(f"[structure] Required file is empty: {rel}")

    for path in iter_repo_files(root):
        rel = path.relative_to(root).as_posix()
        if path.stat().st_size == 0:
            errors.append(f"[hygiene] Unexpected empty file: {rel}")
        if path.name in PLACEHOLDER_NAMES:
            errors.append(f"[hygiene] Unnecessary placeholder file: {rel}")


def check_encoding_and_secrets(root: Path, errors: list[str]) -> dict[Path, str]:
    texts: dict[Path, str] = {}
    for path in iter_repo_files(root):
        rel = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        if b"\x00" in raw:
            errors.append(f"[encoding] NUL byte found in file: {rel}")
            continue
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"[encoding] Invalid UTF-8 in {rel}: {exc}")
            continue
        texts[path] = content
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                errors.append(f"[security] Potential {label} detected in {rel}")
    return texts


def check_markdown_links(root: Path, texts: dict[Path, str], errors: list[str]) -> int:
    anchor_cache: dict[Path, set[str]] = {}
    checked = 0

    for path, content in texts.items():
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        for line_no, raw_line in strip_fenced_blocks(content):
            line = strip_inline_code(raw_line)
            for match in MD_LINK_RE.finditer(line):
                target_raw = match.group(1).strip()
                if target_raw.startswith(("http://", "https://", "mailto:", "tel:")):
                    continue
                if target_raw.startswith("file://"):
                    errors.append(f"[link] Absolute file:// link in {rel}:{line_no}: {target_raw}")
                    continue

                checked += 1
                if "#" in target_raw:
                    file_part, anchor_part = target_raw.split("#", 1)
                else:
                    file_part, anchor_part = target_raw, ""

                file_part = unquote(file_part)
                anchor_part = unquote(anchor_part)

                dest = path if file_part == "" else (path.parent / file_part).resolve()
                try:
                    dest.relative_to(root.resolve())
                except ValueError:
                    errors.append(f"[link] Link escapes repository root in {rel}:{line_no}: {target_raw}")
                    continue

                if not dest.exists():
                    errors.append(f"[link] Broken relative link in {rel}:{line_no}: {target_raw}")
                    continue

                if anchor_part and dest.is_file() and dest.suffix.lower() == ".md":
                    if dest not in anchor_cache:
                        dest_text = texts.get(dest)
                        if dest_text is None:
                            dest_text = dest.read_text(encoding="utf-8")
                        anchor_cache[dest] = extract_anchors(dest_text)
                    if anchor_part.lower() not in anchor_cache[dest]:
                        errors.append(
                            f"[link] Broken anchor '#{anchor_part}' in {rel}:{line_no}: {target_raw}"
                        )
    return checked


def check_requirements(root: Path, texts: dict[Path, str], errors: list[str]) -> int:
    req_path = root / "docs" / "REQUIREMENTS.md"
    if req_path not in texts:
        return 0
    content = texts[req_path]

    defined: list[str] = []
    status_by_prefix: dict[str, Counter[str]] = {p: Counter() for p in REQ_PREFIXES}
    for req_id, status in REQ_ROW_RE.findall(content):
        defined.append(req_id)
        prefix = req_id.split("-", 1)[0]
        status_by_prefix[prefix][status] += 1

    if not defined:
        errors.append("[requirements] No requirement rows parsed from docs/REQUIREMENTS.md")
        return 0

    counts = Counter(defined)
    for req_id, count in sorted(counts.items()):
        if count > 1:
            errors.append(f"[requirements] Duplicate requirement ID: {req_id} ({count} definitions)")

    defined_set = set(defined)
    for prefix in REQ_PREFIXES:
        nums = sorted(int(rid.split("-", 1)[1]) for rid in defined_set if rid.startswith(f"{prefix}-"))
        expected = list(range(1, len(nums) + 1))
        if nums != expected:
            errors.append(
                f"[requirements] Non-contiguous numbering for {prefix}: found {nums}, expected {expected}"
            )

    summary_seen: set[str] = set()
    for prefix, total_s, impl_p0_s, impl_bench_s, planned_s in SUMMARY_ROW_RE.findall(content):
        summary_seen.add(prefix)
        actual_total = sum(status_by_prefix[prefix].values())
        actual_impl_p0 = status_by_prefix[prefix].get("Implemented (Phase 0)", 0)
        actual_impl_bench = status_by_prefix[prefix].get("Implemented (APEX-Bench v1)", 0)
        actual_planned = status_by_prefix[prefix].get("Planned", 0)
        if (int(total_s), int(impl_p0_s), int(impl_bench_s), int(planned_s)) != (
            actual_total,
            actual_impl_p0,
            actual_impl_bench,
            actual_planned,
        ):
            errors.append(
                f"[requirements] Summary mismatch for {prefix}: table says "
                f"total={total_s}, p0={impl_p0_s}, bench={impl_bench_s}, planned={planned_s}; "
                f"actual is total={actual_total}, p0={actual_impl_p0}, bench={actual_impl_bench}, planned={actual_planned}"
            )
    if summary_seen != set(REQ_PREFIXES):
        missing = sorted(set(REQ_PREFIXES) - summary_seen)
        errors.append(f"[requirements] Missing prefix row(s) in Traceability Summary: {missing}")

    # Verify all requirement IDs referenced in Markdown files exist.
    for path, md_text in texts.items():
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        for line_no, line in strip_fenced_blocks(md_text):
            for match in REQ_ID_RE.finditer(line):
                rid = match.group(0)
                if rid not in defined_set:
                    errors.append(f"[requirements] Unknown requirement ID '{rid}' in {rel}:{line_no}")

    return len(defined_set)


def check_consistency(root: Path, texts: dict[Path, str], errors: list[str]) -> None:
    for doc_rel in (
        "README.md",
        "docs/ARCHITECTURE.md",
        "instructions/compact/README.md",
        "instructions/extended/README.md",
    ):
        doc_path = root / doc_rel
        if doc_path not in texts:
            continue
        doc_text = texts[doc_path]
        for module in INTELLIGENCE_MODULES:
            if f"`{module}`" not in doc_text:
                errors.append(f"[consistency] Missing intelligence module `{module}` in {doc_rel}")

    roadmap_path = root / "ROADMAP.md"
    if roadmap_path in texts:
        phases = re.findall(r"^##\s+Phase\s+(\d+)\b", texts[roadmap_path], flags=re.MULTILINE)
        expected_phases = [str(i) for i in range(8)]
        if phases != expected_phases:
            errors.append(
                f"[consistency] ROADMAP.md phases mismatch: found {phases}, expected {expected_phases}"
            )

    changelog_path = root / "CHANGELOG.md"
    if changelog_path in texts and "## [Unreleased]" not in texts[changelog_path]:
        errors.append("[consistency] CHANGELOG.md missing '## [Unreleased]' section")

    readme_path = root / "README.md"
    if readme_path in texts and "not yet released" not in texts[readme_path].lower():
        errors.append("[consistency] README.md must clearly mark installation status as not yet released")


def check_compact_package(root: Path, errors: list[str]) -> None:
    compact_path = root / "instructions" / "compact" / "apex-compact.txt"
    if not compact_path.is_file():
        return
    raw = compact_path.read_bytes()
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        errors.append("[compact] instructions/compact/apex-compact.txt must end with exactly one LF")
    text, lint_errors = check_common_payload_bytes(raw, COMPACT_CHAR_LIMIT, enforce_target=False)
    for err in lint_errors:
        errors.append(f"[compact] {err}")
    if text is None:
        return
    lines = text.splitlines()
    if lines:
        for err in check_priority_order(lines[0]):
            errors.append(f"[compact] {err}")
    for err in check_shared_invariants(text):
        errors.append(f"[compact] {err}")


def check_extended_package(root: Path, errors: list[str]) -> None:
    extended_path = root / "instructions" / "extended" / "apex-extended.txt"
    if not extended_path.is_file():
        return
    raw = extended_path.read_bytes()
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        errors.append("[extended] instructions/extended/apex-extended.txt must end with exactly one LF")
    text, lint_errors = check_common_payload_bytes(raw, EXTENDED_CHAR_LIMIT, enforce_target=False)
    for err in lint_errors:
        errors.append(f"[extended] {err}")
    if text is None:
        return
    expected_labels = [
        "S0 PRIORITY:",
        "S1 INTENT:",
        "S2 CONTEXT:",
        "S3 ROUTE:",
        "S4 EXPERT:",
        "S5 REASON:",
        "S6 EVIDENCE:",
        "S7 VERIFY:",
        "S8 REFINE:",
        "S9 EXECUTE:",
        "S10 COMMUNICATE:",
    ]
    lines = text.splitlines()
    labels = [ln.split(":", 1)[0] + ":" if ":" in ln else ln[:20] for ln in lines]
    if labels != expected_labels:
        errors.append(f"[extended] Section order mismatch: found {labels}, expected {expected_labels}")
    if lines:
        for err in check_priority_order(lines[0]):
            errors.append(f"[extended] {err}")
    for err in check_shared_invariants(text):
        errors.append(f"[extended] {err}")
    for label, pattern in (
        ("S6 claim-source alignment", r"sources support the exact claim"),
        ("S6 maturity distinction", r"generally available capabilities"),
        ("S8 non-numeric criteria", r"No arbitrary numeric self-scores"),
        ("S9 pre-authorization scope", r"unless explicitly pre-authorized in scope"),
        ("S9 unverified success guard", r"Never claim unverified success"),
        ("S10 extra restraint", r"product recommendations, shopping links, quizzes, decor"),
    ):
        if not re.search(pattern, text, re.IGNORECASE):
            errors.append(f"[extended] Missing required semantic clause: {label}")


def check_apex_bench(root: Path, errors: list[str]) -> int:
    ds_path = root / "evaluation" / "datasets" / "apex-bench-v1.jsonl"
    meta_path = root / "evaluation" / "datasets" / "apex-bench-v1.metadata.json"
    rubric_path = root / "evaluation" / "rubrics" / "apex-bench-v1.json"
    if not (ds_path.is_file() and meta_path.is_file() and rubric_path.is_file()):
        return 0
    try:
        cases = load_and_validate_dataset(ds_path, meta_path)
        load_and_validate_rubric(rubric_path)
        load_conditions(root)
        return len(cases)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"[apex-bench] {exc}")
        return 0


def check_license(root: Path, texts: dict[Path, str], errors: list[str]) -> None:
    lic_path = root / "LICENSE"
    if lic_path not in texts:
        return
    lic_text = texts[lic_path]
    for marker in APACHE_REQUIRED_MARKERS:
        if marker not in lic_text:
            errors.append(f"[license] Missing expected Apache 2.0 marker: {marker!r}")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    errors: list[str] = []

    check_structure(root, errors)
    texts = check_encoding_and_secrets(root, errors)
    checked_links = check_markdown_links(root, texts, errors)
    req_count = check_requirements(root, texts, errors)
    check_consistency(root, texts, errors)
    check_compact_package(root, errors)
    check_extended_package(root, errors)
    bench_cases = check_apex_bench(root, errors)
    check_license(root, texts, errors)

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} issue(s)):\n")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("VALIDATION PASSED")
    print(f"  Repository root: {root}")
    print(f"  Files scanned:   {len(texts)}")
    print(f"  Relative links:  {checked_links} checked")
    print(f"  Requirements:    {req_count} unique IDs verified")
    print(f"  Modules:         {len(INTELLIGENCE_MODULES)} verified across README.md, docs/ARCHITECTURE.md, compact & extended READMEs")
    print("  Compact pkg:     UTF-8/ASCII/LF/no-BOM, lint, invariants, and <=1500 budget verified")
    print("  Extended pkg:    UTF-8/ASCII/LF/no-BOM, lint, S0-S10, invariants, and <=5000 budget verified")
    print(f"  APEX-Bench v1:   {bench_cases} cases, manifest SHA-256, rubric, and condition hashes verified")
    print("  License:         Apache 2.0 completeness markers verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
