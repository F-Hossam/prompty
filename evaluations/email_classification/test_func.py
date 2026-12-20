from pathlib import Path
import json
from deepeval.test_case import LLMTestCase
from deepeval.dataset import EvaluationDataset, Golden
from deepeval.metrics import ExactMatchMetric, BaseMetric, AnswerRelevancyMetric
from deepeval import evaluate
from app.features.email_classification import classify
import os
from dotenv import load_dotenv

load_dotenv()
judge = os.getenv("LLM_AS_JUDGE")


def load_dataset(dataset_path: Path) -> tuple:
    """Load the email records from the versioned JSON dataset."""
    with open(dataset_path, "r", encoding="utf-8") as file:
        dataset : dict = json.load(file)

    return dataset["version"], dataset["emails"][:3]


def load_metrics() -> dict:
    exact_match = ExactMatchMetric(
        threshold=1.0,
        verbose_mode=True,
    )

    relevance_metric = AnswerRelevancyMetric(
        threshold=0.8,
        model=judge,
        include_reason=True
    )

    metrics = {
        "relevance": relevance_metric,
        "exact_match": exact_match
    }

    return metrics


def test_email_classification(dataset: list, version: str, prompt: str, prompt_name: str):
    outputs = classify([email["email"] for email in dataset], prompt)
    relevance_cases = list()
    exact_match_cases = list()

    for email, output in zip(dataset, outputs, strict=True):
        relevance_cases.append(
            LLMTestCase(
                input=output["input"],
                actual_output=output["summary"],
            )
        )
        exact_match_cases.append(
            LLMTestCase(
                input=output["input"],
                actual_output=output["category"],
                expected_output=email["class"],
            )
        )

    metrics = load_metrics()
    
    relevance_results = evaluate(test_cases=relevance_cases, metrics=[metrics["relevance"]])
    exact_match_results = evaluate(test_cases=exact_match_cases, metrics=[metrics["exact_match"]])

    result = {
        "dataset_version": version,
        "relevance": relevance_results.model_dump(mode="json"),
        "exact_match": exact_match_results.model_dump(mode="json"),
    }

    output_path = Path(__file__).resolve().parent / f"{prompt_name}_results.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)

    return f"evaluations results are save in {prompt_name}_results.json"
