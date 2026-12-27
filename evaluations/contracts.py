"""Shared data contracts for evaluation, comparison, and monitoring.

Scores and pass rates use fractions (0..1) when their unit is ``ratio``.
Pass-rate deltas use percentage points: 0.90 -> 0.85 is -5.0 pp.
Metric deltas always mean candidate minus reference; direction describes
whether a larger or smaller metric value is favorable. Policies decide severity.
These schemas do not execute evaluations, comparisons, or notification delivery.
"""

from datetime import datetime, timezone
from math import isclose
from typing import Annotated, Literal, Self
from uuid import UUID, uuid4

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StrictInt,
    StringConstraints,
    model_validator,
)


NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
CaseId = StrictInt | NonEmptyStr
NonNegativeFloat = Annotated[float, Field(ge=0)]
Ratio = Annotated[float, Field(ge=0, le=1)]
MetricDirection = Literal["higher_is_better", "lower_is_better"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def require_unique(values: list, label: str) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"{label} must be unique")


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ModelReference(Contract):
    """Model identity and inference settings, excluding credentials."""

    provider: NonEmptyStr
    model: NonEmptyStr
    parameters: dict[str, JsonValue] = Field(default_factory=dict)


class PromptReference(Contract):
    name: NonEmptyStr
    version: NonEmptyStr
    content_hash: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class DatasetReference(Contract):
    name: NonEmptyStr
    version: NonEmptyStr


class MetricDefinition(Contract):
    """Stable metric ID plus the configuration needed to check compatibility."""

    metric_id: NonEmptyStr
    version: NonEmptyStr
    unit: NonEmptyStr
    direction: MetricDirection
    threshold: float | None = None
    parameters: dict[str, JsonValue] = Field(default_factory=dict)
    evaluator: ModelReference | None = None


class MetricResult(Contract):
    score: float | None = None
    passed: bool | None = None
    reason: str | None = None
    error: str | None = None

    @model_validator(mode="after")
    def error_cannot_pass(self) -> Self:
        if self.error is not None and self.passed is True:
            raise ValueError("A metric with an error cannot pass")
        return self


class RequestPerformance(Contract):
    latency_ms: NonNegativeFloat | None = None
    input_tokens: Annotated[int, Field(ge=0, strict=True)] | None = None
    output_tokens: Annotated[int, Field(ge=0, strict=True)] | None = None
    total_tokens: Annotated[int, Field(ge=0, strict=True)] | None = None

    @model_validator(mode="after")
    def validate_token_total(self) -> Self:
        if self.input_tokens is not None and self.output_tokens is not None and self.total_tokens is not None:
            if self.total_tokens != self.input_tokens + self.output_tokens:
                raise ValueError("total_tokens must equal input_tokens + output_tokens")
        return self


class CaseResult(Contract):
    case_id: CaseId
    input: JsonValue
    actual_output: JsonValue
    expected_output: JsonValue = None
    # For classification: {"category": "billing"}, based on the expected label.
    groups: dict[NonEmptyStr, NonEmptyStr] = Field(default_factory=dict)
    metrics: dict[NonEmptyStr, MetricResult]
    performance: RequestPerformance = Field(default_factory=RequestPerformance)


class EvaluationRun(Contract):
    schema_version: Literal["1.0.0"] = "1.0.0"
    run_id: UUID = Field(default_factory=uuid4)
    feature_id: NonEmptyStr
    created_at: AwareDatetime = Field(default_factory=utc_now)
    dataset: DatasetReference
    prompt: PromptReference
    model: ModelReference
    metric_definitions: list[MetricDefinition] = Field(min_length=1)
    cases: list[CaseResult] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_cases_and_metrics(self) -> Self:
        require_unique([case.case_id for case in self.cases], "Case IDs")
        metric_ids = [metric.metric_id for metric in self.metric_definitions]
        require_unique(metric_ids, "Metric IDs")
        for case in self.cases:
            if set(case.metrics) != set(metric_ids):
                raise ValueError("Every case must have a result for each defined metric")
            for definition in self.metric_definitions:
                score = case.metrics[definition.metric_id].score
                if definition.unit == "ratio" and score is not None and not 0 <= score <= 1:
                    raise ValueError("Ratio metric scores must be between 0 and 1")
        return self


class CompatibilityResult(Contract):
    status: Literal["compatible", "incompatible"]
    reasons: list[NonEmptyStr] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_reasons(self) -> Self:
        if (self.status == "incompatible") != bool(self.reasons):
            raise ValueError("Only incompatible comparisons must include reasons")
        return self


class MetricSnapshot(Contract):
    """An aggregate value and the number of cases contributing to it."""

    value: float | None = None
    case_count: Annotated[int, Field(ge=0, strict=True)]
    pass_rate: Ratio | None = None

    @model_validator(mode="after")
    def empty_group_has_no_score(self) -> Self:
        if self.case_count == 0 and (self.value is not None or self.pass_rate is not None):
            raise ValueError("An empty group has no value or pass rate")
        return self


class MetricComparison(Contract):
    metric_id: NonEmptyStr
    unit: NonEmptyStr
    direction: MetricDirection
    # Empty for an overall comparison; {"category": "billing"} for a subgroup.
    groups: dict[NonEmptyStr, NonEmptyStr] = Field(default_factory=dict)
    reference: MetricSnapshot
    candidate: MetricSnapshot
    delta: float | None = None
    pass_rate_delta_pp: float | None = None

    @model_validator(mode="after")
    def validate_deltas(self) -> Self:
        for reference, candidate, delta, scale in (
            (self.reference.value, self.candidate.value, self.delta, 1),
            (self.reference.pass_rate, self.candidate.pass_rate, self.pass_rate_delta_pp, 100),
        ):
            if reference is None or candidate is None:
                if delta is not None:
                    raise ValueError("A delta must be null when either measurement is missing")
            elif delta is None or not isclose(delta, (candidate - reference) * scale, abs_tol=1e-9):
                raise ValueError("Delta must equal candidate minus reference in its declared units")
        if self.unit == "ratio":
            for snapshot in (self.reference, self.candidate):
                if snapshot.value is not None and not 0 <= snapshot.value <= 1:
                    raise ValueError("Ratio metric values must be between 0 and 1")
        return self


class CaseChange(Contract):
    case_id: CaseId
    metric_id: NonEmptyStr
    expected_output: JsonValue = None
    reference_output: JsonValue = None
    candidate_output: JsonValue = None


class ComparisonResult(Contract):
    schema_version: Literal["1.0.0"] = "1.0.0"
    comparison_id: UUID = Field(default_factory=uuid4)
    feature_id: NonEmptyStr
    reference_run_id: UUID
    candidate_run_id: UUID
    created_at: AwareDatetime = Field(default_factory=utc_now)
    compatibility: CompatibilityResult
    metrics: list[MetricComparison] = Field(default_factory=list)
    regressions: list[CaseChange] = Field(default_factory=list)
    improvements: list[CaseChange] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_comparison(self) -> Self:
        if self.reference_run_id == self.candidate_run_id:
            raise ValueError("Reference and candidate must be different runs")
        if self.compatibility.status == "incompatible" and (
            self.metrics or self.regressions or self.improvements
        ):
            raise ValueError("Incompatible runs cannot contain comparison outcomes")
        keys = [(m.metric_id, tuple(sorted(m.groups.items()))) for m in self.metrics]
        require_unique(keys, "Metric/group comparisons")
        regressions = [(c.case_id, c.metric_id) for c in self.regressions]
        improvements = [(c.case_id, c.metric_id) for c in self.improvements]
        require_unique(regressions, "Regressions")
        require_unique(improvements, "Improvements")
        if set(regressions) & set(improvements):
            raise ValueError("A case/metric cannot both regress and improve")
        return self


class PolicyFinding(Contract):
    rule_id: NonEmptyStr
    metric_id: NonEmptyStr
    severity: Literal["info", "warning", "critical"]
    message: NonEmptyStr
    unit: NonEmptyStr
    observed_delta: float
    threshold: NonNegativeFloat
    groups: dict[NonEmptyStr, NonEmptyStr] = Field(default_factory=dict)
    case_ids: list[CaseId] = Field(default_factory=list)


class PolicyAssessment(Contract):
    schema_version: Literal["1.0.0"] = "1.0.0"
    assessment_id: UUID = Field(default_factory=uuid4)
    comparison_id: UUID
    policy_id: NonEmptyStr
    policy_version: NonEmptyStr
    assessed_at: AwareDatetime = Field(default_factory=utc_now)
    findings: list[PolicyFinding] = Field(default_factory=list)
