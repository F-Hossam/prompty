import unittest
from uuid import uuid4

from pydantic import ValidationError

from evaluations.contracts import (
    CaseChange,
    CaseResult,
    ComparisonResult,
    CompatibilityResult,
    DatasetReference,
    EvaluationRun,
    MetricComparison,
    MetricDefinition,
    MetricResult,
    MetricSnapshot,
    ModelReference,
    PolicyAssessment,
    PolicyFinding,
    PromptReference,
    RequestPerformance,
)


def make_run():
    return EvaluationRun(
        feature_id="email_classification",
        dataset=DatasetReference(name="support_emails", version="1.0.0"),
        prompt=PromptReference(name="zero-shot", version="1.0.0", content_hash="a" * 64),
        model=ModelReference(provider="ollama", model="example-model"),
        metric_definitions=[MetricDefinition(
            metric_id="exact_match", version="1", unit="ratio",
            direction="higher_is_better", threshold=1.0,
        )],
        cases=[CaseResult(
            case_id=1, input="Please refund the duplicate charge.",
            expected_output={"category": "billing"},
            actual_output={"category": "billing", "summary": "Requests a refund."},
            groups={"category": "billing"},
            metrics={"exact_match": MetricResult(score=1.0, passed=True)},
            performance=RequestPerformance(latency_ms=120, input_tokens=10,
                                           output_tokens=5, total_tokens=15),
        )],
    )


class ContractTests(unittest.TestCase):
    def test_run_round_trip_preserves_case_identity_and_structured_output(self):
        run = make_run()
        restored = EvaluationRun.model_validate_json(run.model_dump_json())
        self.assertEqual(restored, run)
        self.assertIsInstance(restored.cases[0].case_id, int)
        self.assertEqual(restored.cases[0].actual_output["category"], "billing")
        self.assertIsNotNone(restored.created_at.tzinfo)

    def test_duplicate_ids_unknown_or_missing_metrics_are_rejected(self):
        for mutation in ("duplicate_case", "duplicate_metric", "missing_metric", "unknown_metric"):
            data = make_run().model_dump(mode="json")
            if mutation == "duplicate_case":
                data["cases"].append(data["cases"][0])
            elif mutation == "duplicate_metric":
                data["metric_definitions"].append(data["metric_definitions"][0])
            elif mutation == "missing_metric":
                data["cases"][0]["metrics"] = {}
            else:
                data["cases"][0]["metrics"]["unknown"] = {"score": 1}
            with self.subTest(mutation=mutation), self.assertRaises(ValidationError):
                EvaluationRun.model_validate(data)

    def test_missing_data_is_not_zero_and_empty_groups_have_no_score(self):
        self.assertIsNone(RequestPerformance().total_tokens)
        self.assertIsNone(MetricResult().passed)
        self.assertIsNone(MetricSnapshot(case_count=0).pass_rate)
        with self.assertRaises(ValidationError):
            MetricSnapshot(case_count=0, value=0)

    def test_invalid_measurements_errors_and_extra_fields_are_rejected(self):
        for data in ({"latency_ms": -1}, {"latency_ms": float("nan")},
                     {"latency_ms": float("inf")}, {"total_tokens": 1.5},
                     {"input_tokens": 10, "output_tokens": 5, "total_tokens": 20}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                RequestPerformance(**data)
        with self.assertRaises(ValidationError):
            MetricResult(passed=True, error="Judge request failed")
        with self.assertRaises(ValidationError):
            ModelReference(provider="openai", model="example", api_key="not-allowed")

    def test_percentage_point_deltas_and_json_round_trip(self):
        metric = MetricComparison(
            metric_id="accuracy", unit="ratio", direction="higher_is_better",
            reference=MetricSnapshot(value=0.9, case_count=80, pass_rate=0.9),
            candidate=MetricSnapshot(value=0.85, case_count=80, pass_rate=0.85),
            delta=-0.05, pass_rate_delta_pp=-5,
        )
        report = ComparisonResult(
            feature_id="email_classification", reference_run_id=uuid4(), candidate_run_id=uuid4(),
            compatibility=CompatibilityResult(status="compatible"), metrics=[metric],
        )
        self.assertEqual(ComparisonResult.model_validate_json(report.model_dump_json()), report)
        data = metric.model_dump()
        data["pass_rate_delta_pp"] = -0.05
        with self.assertRaises(ValidationError):
            MetricComparison.model_validate(data)
        data = metric.model_dump()
        data["candidate"]["value"] = None
        with self.assertRaises(ValidationError):
            MetricComparison.model_validate(data)

    def test_incompatible_runs_cannot_claim_outcomes(self):
        kwargs = dict(feature_id="email_classification", reference_run_id=uuid4(), candidate_run_id=uuid4(),
                      compatibility=CompatibilityResult(status="incompatible", reasons=["Different datasets"]))
        self.assertEqual(ComparisonResult(**kwargs).metrics, [])
        with self.assertRaises(ValidationError):
            ComparisonResult(**kwargs, regressions=[CaseChange(case_id=1, metric_id="exact_match")])
        with self.assertRaises(ValidationError):
            CompatibilityResult(status="incompatible")

    def test_a_case_metric_cannot_regress_and_improve_or_compare_itself(self):
        run_id = uuid4()
        kwargs = dict(feature_id="email_classification", reference_run_id=run_id,
                      candidate_run_id=uuid4(), compatibility=CompatibilityResult(status="compatible"))
        change = CaseChange(case_id=1, metric_id="exact_match")
        with self.assertRaises(ValidationError):
            ComparisonResult(**kwargs, regressions=[change], improvements=[change])
        kwargs["candidate_run_id"] = run_id
        with self.assertRaises(ValidationError):
            ComparisonResult(**kwargs)

    def test_policy_assessment_references_comparison_and_keeps_policy_separate(self):
        assessment = PolicyAssessment(
            comparison_id=uuid4(), policy_id="release_checks", policy_version="1",
            findings=[PolicyFinding(
                rule_id="accuracy_drop", metric_id="exact_match", severity="warning",
                message="Accuracy decreased by 5 percentage points.",
                unit="percentage_points", observed_delta=-5, threshold=3, case_ids=[1],
            )],
        )
        self.assertEqual(PolicyAssessment.model_validate_json(assessment.model_dump_json()), assessment)


if __name__ == "__main__":
    unittest.main()
