# About Prompty

Prompty is a platform that provides AI-powered features through a web workspace and API. Email classification is the first implemented feature: users submit an email and receive a category and a short summary.

Evaluation, comparison, and reporting support our engineering team as we improve these features. They are internal tools, separate from the user-facing workspace.

- [Platform vision and scope](docs/About.md)
- [Email classification: behavior, API, and evaluations](docs/email-classification.md)
- [Frontend setup and deployment configuration](ui/README.md)
- [Cloudflare API deployment settings](docs/cloudflare.md)

# What I'm Doing (Currently)

The current focus is completing the first feature and preparing the platform for deployment:

- Email classification is connected from the Next.js interface to FastAPI and a configured model provider.
- The API validates inputs and outputs and handles provider failures, including rate limits.
- Internal evaluations measure classification accuracy, summary relevance, per-request latency, and token usage.
- Shared Pydantic contracts are defined for evaluation runs, comparisons, and policy assessments.
- Cloudflare API deployment is configured and locally verified with a mock provider; live deployment is pending. Comparison calculations, policy execution, and MLflow publishing remain planned work.

Access is direct; sign-in and sign-out are not implemented. The sidebar currently contains email classification only.

# Results Achieved

- Built a working email classification API and connected browser interface.
- Added shared synchronous and asynchronous clients for OpenAI-compatible providers, including OpenAI, Ollama, and compatible hosted endpoints.
- Added bounded concurrent evaluation requests, preserving dataset/output/usage alignment.
- Prepared a versioned dataset containing 16,338 English support messages with stable IDs.
- Added zero-shot and few-shot prompts, DeepEval metrics, and local JSON result exports.
- Added mocked backend tests, contract validation tests, and browser tests covering submissions, errors, cancellation, JSON output, hydration, and responsive layouts.
- Configured the frontend for static export.

Run verification from the project root after installing dependencies:

```bash
.venv/bin/python -m unittest discover -s api/tests -v
.venv/bin/python -m unittest discover -s evaluations/tests -v
cd ui
npm run typecheck
npm run build
npx playwright install chromium
npm test
```

API and browser tests mock model calls. Running the evaluation command below uses the configured classifier and judge and can incur provider usage.

# Architecture

```text
ui/                         Next.js user interface
api/                        FastAPI endpoints, request/response models, shared LLM configuration
app/features/               AI feature implementations
app/prompts/                Feature prompt definitions
datasets/                  Feature evaluation datasets
evaluations/               Internal evaluation runners, contracts, and comparison scaffolding
monitoring/                Internal policy/reporting scaffolding
docs/                      Platform and feature documentation
```

The live request path is browser → FastAPI → shared async model client → provider. The API returns validated public fields to the browser. Internal evaluation runners invoke the feature separately and save results locally.

## Local development

Use Python, Node.js/npm, and `uv`. The current Python development environment uses 3.14.

For a new checkout:

```bash
uv venv --python 3.14
uv pip install --python .venv/bin/python -r pyproject.toml --extra test
cp .env.example .env
cd ui
npm install
```

Configure the root `.env` for a model you can access:

| Variable | Purpose |
| --- | --- |
| `LLM_PROVIDER` | `openai`, `ollama`, or `openai-compatible` |
| `DEFAULT_MODEL` | Model name or served model tag |
| `OPENAI_API_KEY` | Provider key; local Ollama uses a placeholder when omitted |
| `OPENAI_BASE_URL` | OpenAI-compatible endpoint; Ollama uses `/v1/`, not `/api/` |
| `API_CORS_ORIGINS` | Comma-separated browser origins allowed to call the API |

Start the API from the project root:

```bash
.venv/bin/python -m uvicorn api.api:app --reload
```

Start the UI in a separate terminal, also from the project root:

```bash
make run_ui
```

Open http://localhost:3000. Interactive API documentation is at http://localhost:8000/docs.

The UI defaults to an API at `http://localhost:8000`. To change it, set `NEXT_PUBLIC_API_BASE_URL` in `ui/.env.local` using `ui/.env.example`. For a deployed static UI, configure this value before building and set the API's allowed origins accordingly. Provider credentials belong only in the API environment.

## Internal evaluations

Install the evaluation dependency and activate the environment before using Make:

```bash
uv pip install --python .venv/bin/python deepeval
source .venv/bin/activate
make test_classify
```

Set `LLM_AS_JUDGE`, `EVALUATION_KEY`, and `EVALUATION_BASE_URL` in the root `.env`. The judge can use a different provider from the classifier.

The runner currently evaluates the first **four** dataset records with each prompt. Results are saved under `evaluations/email_classification/test_results/runs/`. See the [feature documentation](docs/email-classification.md) for the result format and limitations.

# Design Decisions

- Keep user-facing AI features separate from internal evaluation and reporting.
- Reuse model clients across features and requests; close them at application shutdown.
- Use Pydantic models for API boundaries and shared evaluation contracts.
- Keep prompt definitions outside application code.
- Treat example emails as input shortcuts; display results only after a successful API call.
- Keep the UI statically exportable and configure its API URL at build time.
- Keep deterministic comparison calculations separate from configurable policy rules and notification delivery.
- Consider MLflow for internal experiment tracking and reports. It is not integrated yet.

# What Did Not Work

- Public dataset labels did not directly match the classifier's four categories; queue labels required mapping and review.
- The current mapped dataset contains no `account` examples, so it cannot measure account accuracy.
- Earlier direct script execution caused package import errors; evaluation commands now use module execution from the project root.
- A shared provider URL could accidentally route judge calls to the wrong provider; classifier and judge settings are now separate.
- Provider/model names containing `/` were interpreted as directories; export filenames now encode those names safely.
- Result filenames still overwrite earlier results for the same model/prompt. Unique run history and contract-based exports are not yet connected.
- Full-dataset quality, automated regression detection, alert delivery, and production deployment have not been demonstrated by the current workflow.
