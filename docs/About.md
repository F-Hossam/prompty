# About Prompty

Prompty is a platform for using AI-powered features through a shared web workspace and API. Its first feature classifies email bodies and summarizes their main requests. Additional features can be added behind the same navigation, API conventions, and model configuration.

The immediate audience is people who need these features in their work. They access the platform directly, without sign-in in the current implementation.

We also maintain internal evaluation tools to understand output quality, compare prompts and models, and eventually identify regressions before release. Evaluation and reporting are for our engineering team; users interact with the features themselves.

See the [README](../README.md) for local setup and the [email classification document](email-classification.md) for the first feature's implementation.

# What I'm Doing (Currently)

The current delivery focus is a usable first feature and a repeatable engineering workflow:

- Provide email classification through a responsive interface and validated API.
- Support hosted and locally served models through OpenAI-compatible endpoints.
- Evaluate feature quality and measure latency/token usage internally.
- Establish shared contracts before connecting comparison and reporting.
- Prepare for Cloudflare hosting of the static frontend and configure its connection to an accessible API.

The current scope includes one feature. A feature directory, authentication, production deployment, and internal MLflow integration have not been delivered.

# Results Achieved

- Connected email input in Next.js to inference through FastAPI.
- Added request/response validation, provider error responses, and CORS configuration.
- Centralized model settings and client reuse.
- Created prompt variants and a versioned evaluation dataset.
- Implemented internal DeepEval checks and classifier performance measurements.
- Defined reusable Pydantic contracts for runs, comparisons, and policy findings.
- Added automated checks for API behavior, shared clients, contracts, and browser interactions.

These results demonstrate a working local feature and evaluation foundation. They do not establish full-dataset quality, production usage, or improvement between model/prompt versions.

# Architecture

The platform has two workflows:

| Workflow | Purpose | Main components |
| --- | --- | --- |
| Feature delivery | Accept user input and return useful AI output | Next.js UI, FastAPI, feature code, shared LLM clients |
| Internal quality | Evaluate behavior and prepare release decisions | Datasets, prompts, DeepEval runners, contracts, future comparison/policy/reporting modules |

The UI is a static Next.js export that calls the API from the browser. The API validates public data, invokes the selected feature, and keeps model credentials on the server. The API is not bundled into the static UI export.

The internal evaluation workflow currently saves JSON results. `evaluations/compare.py`, `monitoring/policies.py`, and `monitoring/reporting.py` are scaffolding. Shared contracts define their intended data boundaries, but calculation, policy assessment, publishing, and notifications are not wired up.

Local setup and environment variables are documented in the [README](../README.md#architecture).

# Design Decisions

- Build concrete AI-powered features on a shared platform.
- Prove reusable infrastructure against email classification before extending it to more features.
- Give users direct feature access; keep engineering reports internal.
- Share provider configuration and connection pools across features.
- Support OpenAI-compatible model endpoints. Providers with different protocols require their own adapter.
- Use deterministic code for future comparisons and policy decisions; AI judges can supply evaluation scores upstream.
- Keep contracts independent of reporting tools. MLflow is the intended internal tracking/reporting integration under discussion; Grafana may be useful later for production operations.
- Use externally sourced evaluation data for now. Automated dataset generation and production-log ingestion are outside the current implementation.

# What Did Not Work

- The repository's earlier description positioned Prompty as a standalone evaluation platform for external teams. It no longer described the product being built.
- Universal external application integration introduced scope beyond the current goal of delivering our own AI features. That integration is deferred.
- Public support datasets did not align directly with the feature's categories and still have coverage limitations after mapping.
- Small evaluation samples can demonstrate the workflow but cannot justify broad quality claims.
- Comparison contracts alone do not provide run history, regression detection, alerting, or reports. These remain implementation work.
- Cloudflare API deployment is configured and locally verified with a mock provider. Live API/UI deployment has not yet been verified; the frontend and API are separate deployments.
