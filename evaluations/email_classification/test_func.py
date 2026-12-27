from pathlib import Path
from urllib.parse import quote
import asyncio
import json
import math
from time import perf_counter
from deepeval.test_case import LLMTestCase
from deepeval.metrics import ExactMatchMetric, AnswerRelevancyMetric
from deepeval import evaluate
from app.features.email_classification import classify_async
from deepeval.models.llms import OpenAIModel

import os
from dotenv import load_dotenv

load_dotenv()
judge = os.getenv("LLM_AS_JUDGE")
evaluation_api_key = os.getenv("EVALUATION_KEY")
evaluation_base_url = os.getenv("EVALUATION_BASE_URL")
evaluation_model = OpenAIModel(
    model=judge,
    api_key=evaluation_api_key,
    base_url=evaluation_base_url
)


def load_dataset(dataset_path: Path) -> tuple:
    """Load the email records from the versioned JSON dataset."""
    with open(dataset_path, "r", encoding="utf-8") as file:
        dataset : dict = json.load(file)

    return dataset["version"], dataset["emails"][:4]


def load_metrics() -> dict:
    exact_match = ExactMatchMetric(
        threshold=1.0,
        verbose_mode=True,
    )

    relevance_metric = AnswerRelevancyMetric(
        threshold=0.8,
        model=evaluation_model,
        include_reason=True
    )

    metrics = {
        "relevance": relevance_metric,
        "exact_match": exact_match
    }

    return metrics


async def load_outputs(dataset, prompt, max_concurrency: int = 4):
    """Classify concurrently while preserving dataset order and usage alignment."""
    if isinstance(max_concurrency, bool) or not isinstance(max_concurrency, int) or max_concurrency < 1:
        raise ValueError("max_concurrency must be a positive integer")
    if not dataset:
        return [], []

    semaphore = asyncio.Semaphore(max_concurrency)
    async def classify_one(email):
        async with semaphore:
            started = perf_counter()
            output, usage = await classify_async(email["email"], prompt)
            output["latency_ms"] = (perf_counter() - started) * 1000
            return output, usage

    tasks = [asyncio.create_task(classify_one(email)) for email in dataset]
    try:
        results = await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    outputs, usages = zip(*results)
    return list(outputs), list(usages)


def measure_performance(outputs: list[dict], dataset: list[dict], usage: list,
                        max_latency_ms: float | None = None,
                        max_total_tokens: int | None = None) -> dict:
    """Report classifier performance; unset limits produce no pass/fail verdict."""
    for limit in (max_latency_ms, max_total_tokens):
        if limit is not None and (not math.isfinite(limit) or limit < 0):
            raise ValueError("Performance limits must be finite and non-negative")

    requests = []
    for email, output, request_usage in zip(dataset, outputs, usage, strict=True):
        token_usage = {
            "input_tokens": request_usage.input_tokens if request_usage else None,
            "output_tokens": request_usage.output_tokens if request_usage else None,
            "total_tokens": request_usage.total_tokens if request_usage else None,
        }
        latency = output["latency_ms"]
        total_tokens = token_usage["total_tokens"]
        requests.append({
            "id": email["id"],
            "latency_ms": latency,
            **token_usage,
            "latency_passed": latency <= max_latency_ms if max_latency_ms is not None else None,
            "token_usage_passed": (
                total_tokens is not None and total_tokens <= max_total_tokens
                if max_total_tokens is not None else None
            ),
        })

    def total(field):
        values = [request[field] for request in requests]
        return sum(values) if values and all(value is not None for value in values) else None

    verdicts = [request[key] for request in requests
                for key in ("latency_passed", "token_usage_passed")
                if request[key] is not None]
    return {
        "limits": {"max_latency_ms": max_latency_ms, "max_total_tokens": max_total_tokens},
        "requests": requests,
        "summary": {
            "request_count": len(requests),
            "mean_latency_ms": total("latency_ms") / len(requests) if requests else None,
            "max_latency_ms": max((r["latency_ms"] for r in requests), default=None),
            "input_tokens": total("input_tokens"),
            "output_tokens": total("output_tokens"),
            "total_tokens": total("total_tokens"),
            "passed": all(verdicts) if verdicts else None,
        },
    }


def test_email_classification(outputs: list[dict], dataset: list[dict], version: str, prompt_name: str,
                              usage: list,
                              max_latency_ms: float | None = None,
                              max_total_tokens: int | None = None):
    performance = measure_performance(outputs, dataset, usage, max_latency_ms, max_total_tokens)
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
    model_name = outputs[0]["model_name"]

    result = {
        "dataset_version": version,
        "model_name": model_name,
        "performance": performance,
        "relevance": relevance_results.model_dump(mode="json"),
        "exact_match": exact_match_results.model_dump(mode="json"),
    }

    # Encode separators so provider/model names remain one filename component.
    filename = f"{quote(model_name, safe='')}_{quote(prompt_name, safe='')}_results.json"
    output_path = Path(__file__).resolve().parent / "test_results" / "runs" / filename
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)

    return f"Evaluation results saved to {output_path}"
