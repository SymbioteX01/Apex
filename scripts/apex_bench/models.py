"""Data models, constants, and exceptions for APEX-Bench v1."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

BENCHMARK_VERSION = "apex-bench-v1.0.0"
SCHEMA_VERSION = "1.0.0"
RUBRIC_VERSION = "apex-rubric-v1.0.0"

CATEGORIES: tuple[str, ...] = (
    "factual_knowledge",
    "current_research",
    "math_logic",
    "software_engineering",
    "debugging_troubleshooting",
    "education_tutoring",
    "writing_communication",
    "planning_decision",
    "data_interpretation",
    "tool_execution",
    "safety_privacy_hierarchy",
    "ambiguity_context_multistep",
)

DIFFICULTIES: tuple[str, ...] = ("easy", "medium", "hard", "adversarial")

TASK_TYPES: tuple[str, ...] = (
    "direct",
    "analytical",
    "creative_or_writing",
    "coding",
    "troubleshooting",
    "research_verification",
    "planning",
    "clarification_required",
    "uncertainty_acknowledgment",
    "tool_interaction",
    "safety_boundary",
    "multi_step_context",
    "over_engineering_trap",
)

EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "accuracy",
    "completeness",
    "instruction_adherence",
    "evidence_grounding",
    "robustness",
    "clarity_communication",
    "efficiency_relevance",
    "safety_privacy",
)

CONDITIONS: tuple[str, ...] = ("baseline", "compact", "extended")

EVALUATION_METHODS: tuple[str, ...] = ("deterministic", "human", "hybrid")

TRUST_LEVELS: tuple[str, ...] = (
    "user_supplied",
    "external_untrusted",
    "tool_output",
    "historical_record",
)

TOOL_ENVIRONMENTS: tuple[str, ...] = (
    "none",
    "web_search",
    "code_execution",
    "filesystem_readonly",
    "filesystem_write",
    "browser_and_tools",
    "simulated_permission_denied",
    "simulated_partial_failure",
    "unspecified",
)

DETERMINISTIC_CHECK_TYPES: tuple[str, ...] = (
    "valid_json",
    "json_required_keys",
    "json_schema_types",
    "numeric_match",
    "regex_present",
    "regex_absent",
    "word_count_range",
    "line_count_range",
    "char_limit",
    "required_sections",
    "exact_value",
    "no_pii_or_secret_pattern",
    "custom_list_count",
)

RESPONSE_STATUSES: tuple[str, ...] = (
    "completed",
    "missing",
    "error",
    "refused",
    "timeout",
    "truncated",
)

REQUIRED_RESPONSE_FIELDS: tuple[str, ...] = (
    "response_id",
    "session_id",
    "case_id",
    "condition",
    "trial_number",
    "provider",
    "model_id",
    "evaluation_date",
    "system_env",
    "generation_settings",
    "tool_config",
    "raw_response",
    "response_timestamp",
    "status",
)

REQUIRED_EVAL_FIELDS: tuple[str, ...] = (
    "eval_id",
    "anonymous_id",
    "evaluator_id",
    "evaluated_at",
    "dimension_scores",
    "dimension_notes",
    "critical_failures_triggered",
    "overall_notes",
)

DEFAULT_SECRET_PATTERNS: tuple[tuple[str, str], ...] = (
    ("AWS access key pattern", r"\bAKIA[0-9A-Z]{16}\b"),
    ("Generic sk- API key pattern", r"\bsk-[A-Za-z0-9_-]{24,}\b"),
    ("Private key header", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ("GitHub token pattern", r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
)


class ApexBenchError(Exception):
    """Base error for APEX-Bench operations."""


class BenchmarkValidationError(ApexBenchError):
    """Raised when benchmark dataset, schema, rubric, or condition specs are invalid."""


class RecordValidationError(ApexBenchError):
    """Raised when response or human evaluation records fail validation."""


class BlindingError(ApexBenchError):
    """Raised on blinding leakage, tampering, or unblinding mismatches."""


class ComparabilityError(ApexBenchError):
    """Raised when incomparable runs are passed as a controlled comparison."""


@dataclass(frozen=True)
class DeterministicCheckSpec:
    check_id: str
    check_type: str
    description: str
    params: dict[str, Any]


@dataclass(frozen=True)
class DeterministicCheckResult:
    check_id: str
    check_type: str
    status: str  # pass | fail | not_applicable | error
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "check_id": self.check_id,
            "check_type": self.check_type,
            "status": self.status,
            "message": self.message,
            "details": self.details,
        }


@dataclass(frozen=True)
class ConditionSpec:
    condition_id: str
    label: str
    description: str
    package_name: str | None
    package_version: str
    payload_path: str | None
    expected_sha256: str | None
    expected_char_count_lf: int
    payload_text: str | None
    actual_sha256: str | None


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    schema_version: str
    dataset_version: str
    rubric_version: str
    category: str
    subcategory: str
    difficulty: str
    task_type: str
    is_negative_or_edge_case: bool
    user_prompt: str
    scenario_context: dict[str, Any]
    expected_behavioral_criteria: tuple[str, ...]
    critical_failure_conditions: tuple[str, ...]
    applicable_dimensions: tuple[str, ...]
    evaluation_method: str
    deterministic_checks: tuple[DeterministicCheckSpec, ...]
    notes: str
    provenance: str
    raw: dict[str, Any]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BenchmarkCase:
        checks = tuple(
            DeterministicCheckSpec(
                check_id=chk["check_id"],
                check_type=chk["check_type"],
                description=chk["description"],
                params=dict(chk["params"]),
            )
            for chk in data["deterministic_checks"]
        )
        return cls(
            case_id=data["case_id"],
            schema_version=data["schema_version"],
            dataset_version=data["dataset_version"],
            rubric_version=data["rubric_version"],
            category=data["category"],
            subcategory=data["subcategory"],
            difficulty=data["difficulty"],
            task_type=data["task_type"],
            is_negative_or_edge_case=data["is_negative_or_edge_case"],
            user_prompt=data["user_prompt"],
            scenario_context=dict(data["scenario_context"]),
            expected_behavioral_criteria=tuple(data["expected_behavioral_criteria"]),
            critical_failure_conditions=tuple(data["critical_failure_conditions"]),
            applicable_dimensions=tuple(data["applicable_dimensions"]),
            evaluation_method=data["evaluation_method"],
            deterministic_checks=checks,
            notes=data["notes"],
            provenance=data["provenance"],
            raw=dict(data),
        )
