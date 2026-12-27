# About Email Classification

Email classification is Prompty's first AI-powered feature. It accepts the body of a customer email and returns a category and a concise summary of the main request.

| Category | Intended meaning |
| --- | --- |
| `billing` | Charges, payments, invoices, refunds, subscriptions, and related requests |
| `technical` | Errors, bugs, outages, troubleshooting, and functionality issues |
| `account` | Login, authentication, account recovery, profile changes, and account closure |
| `general` | Feedback, feature suggestions, and other inquiries |

Users access the feature from the platform sidebar or through its API. Evaluation results and operational reporting are for our engineering team.

See the [platform README](../README.md) for shared setup and the [platform vision](About.md) for broader scope.

# What I'm Doing (Currently)

The feature is connected end to end: input in the browser, validation in FastAPI, model inference through a shared client, and a validated response displayed in the UI.

Current internal work includes evaluation and preparation for cross-run comparison. Shared contracts exist, but the evaluation writer has not adopted them and the comparison/reporting modules are not implemented.

## Using the feature

1. Start the API and UI using the [README instructions](../README.md#local-development).
2. Open http://localhost:3000/email-classification/.
3. Paste an email body or select a sample email.
4. Select **Classify email**.
5. Review the category and summary, switch to JSON, or copy the response.

Samples populate the input without producing a result. Editing the email clears its result and cancels a pending browser request. Provider errors retain the input so the user can retry.

# Results Achieved

- Implemented `POST /email-classification` with Pydantic input and output validation.
- Connected the browser to the API with loading, error, retry, and cancellation behavior.
- Restricted public output to `category` and `summary`; prompts, model metadata, and usage remain internal.
- Added provider error handling and browser CORS configuration.
- Added exact-match classification and AI-judged summary relevance evaluations.
- Recorded per-request latency and input/output/total tokens, with optional performance limits.
- Added bounded concurrency with a default of four in-flight classification requests.
- Prepared dataset version `1.0.0` with 16,338 English messages and sequential IDs.

The runner currently selects four messages, not the full dataset. Saved sample runs establish execution evidence, not a reliable estimate of full-dataset accuracy or an improvement between prompts.

# Architecture

```text
Next.js email workbench
        ↓ POST /email-classification
FastAPI + EmailInput / EmailOutput
        ↓
classify_async + shared LLM configuration
        ↓
OpenAI-compatible model endpoint
```

| File | Responsibility |
| --- | --- |
| `api/api.py` | HTTP endpoint, prompt loading, CORS, error mapping, and client shutdown |
| `api/models/email_classification.py` | Validated request/response schemas |
| `api/config.py` | Shared provider settings and lazy model clients |
| `app/features/email_classification.py` | Prompt loading and sync/async inference |
| `app/prompts/email_classification/first.yml` | Zero-shot evaluation prompt |
| `app/prompts/email_classification/second.yml` | Few-shot prompt used by the API and evaluation runner |
| `ui/src/components/email-workbench.tsx` | Input, submission, result, JSON, and sample interactions |
| `ui/src/lib/api.ts` | Browser request and response validation |
| `datasets/email_classification/emails.json` | Versioned labeled dataset |
| `evaluations/email_classification/test_func.py` | Dataset loading, inference, metrics, and JSON export |
| `evaluations/email_classification/test_runner.py` | Run both prompts on one shared async-client event loop |

## API contract

Request body: a string containing 1–20,000 characters after trimming surrounding whitespace. The endpoint classifies one email per request.

```bash
curl -X POST http://localhost:8000/email-classification \
  -H 'Content-Type: application/json' \
  -d '{"body":"I was charged twice. Please refund the duplicate payment."}'
```

Example response; the actual summary depends on the model:

```json
{
  "category": "billing",
  "summary": "Requests a refund for a duplicate payment."
}
```

| Status | Meaning |
| --- | --- |
| `200` | Validated classification and summary |
| `422` | Missing, empty, incorrectly typed, or oversized input |
| `429` | Model provider rate limit; forwards `Retry-After` when supplied |
| `502` | Upstream rejection or invalid model output |
| `503` | Model service connection failure |
| `504` | Model request timeout |

Provider error details are not returned verbatim. CORS exposes `Retry-After` to allowed browser origins. This handles provider rate-limit exceptions; an application-owned per-user request quota is not implemented.

## Evaluation workflow

From the project root, with the virtual environment activated and the judge configured:

```bash
make test_classify
```

The classifier uses `LLM_PROVIDER`, `DEFAULT_MODEL`, `OPENAI_API_KEY`, and `OPENAI_BASE_URL`. The relevance judge independently uses `LLM_AS_JUDGE`, `EVALUATION_KEY`, and `EVALUATION_BASE_URL`.

For each prompt, the runner:

1. Loads the first four dataset records.
2. Generates outputs concurrently, preserving input order and separate usage records.
3. Evaluates summary relevance with a threshold of `0.8`.
4. Compares predicted categories to expected dataset classes with an exact-match threshold of `1.0`.
5. Records classifier request latency and token usage, excluding judge calls.
6. Saves a JSON file containing `dataset_version`, `model_name`, `performance`, `relevance`, and `exact_match`.

Files are saved to `evaluations/email_classification/test_results/runs/{encoded_model}_{encoded_prompt}_results.json`. Slashes and other unsafe name characters are encoded, and missing directories are created automatically. The same model/prompt filename is overwritten on another run.

Optional `max_latency_ms` and `max_total_tokens` arguments to `test_email_classification()` enable per-request performance verdicts. With no limits, measurements are reported without a performance verdict. These are separate from the quality metric thresholds.

## Dataset

The input data comes from the [Tobi-Bueck customer-support-tickets dataset](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets), filtered to `language == "en"`. Each exported `email` contains only the original body, not its subject. Queue labels were mapped into feature categories.

```json
{
  "version": "1.0.0",
  "emails": [
    {"id": 1, "email": "Example email body", "class": "technical"}
  ]
}
```

| Mapped class | Records |
| --- | ---: |
| `technical` | 10,416 |
| `general` | 4,327 |
| `billing` | 1,595 |
| `account` | 0 |

## Verification

```bash
.venv/bin/python -m unittest discover -s api/tests -v
cd ui
npm run typecheck
npm run build
npm test
```

Backend and browser tests use mocked model responses. They verify behavior without establishing live-provider quality or availability.

# Design Decisions

- Accept body-only input and return a small typed response.
- Select the API prompt on the server; users do not submit system prompts or choose providers through this endpoint.
- Keep provider credentials on the server and allow the UI API origin to be configured separately.
- Reuse shared clients, including across concurrent evaluation calls.
- Measure request latency after acquiring a concurrency slot, excluding local queue wait time.
- Keep usage separate from model-generated output; preserve dataset alignment through strict pairing.
- Treat unknown token usage as unavailable rather than zero.
- Store dataset IDs to support future case-level regression analysis.

# What Did Not Work

- The initial Bitext dataset did not provide technical coverage and was replaced with the support-ticket dataset.
- Department queues are an imperfect proxy for email intent. Individual labels need review before they are treated as trusted evaluation ground truth.
- The mapped dataset lacks account examples and is imbalanced across the other classes.
- Four evaluated messages cannot establish overall accuracy or statistically meaningful prompt improvements.
- Native Ollama `/api/` URLs do not match the OpenAI client configuration; use an OpenAI-compatible `/v1/` endpoint.
- Classifier and judge providers can differ; sharing their endpoint settings caused authentication problems.
- Current exports overwrite matching model/prompt files and do not yet emit the shared `EvaluationRun` contract.
- Baselines, deterministic comparison calculations, policy execution, MLflow reporting, and production deployment remain pending.
