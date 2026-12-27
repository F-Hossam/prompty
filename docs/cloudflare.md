# Cloudflare API deployment

The API and UI are separate deployments. This document covers the Python API Worker first.

## Build settings

Use these fields in the Cloudflare Worker build configuration:

| Field | Value |
| --- | --- |
| Root directory | `/` (repository root) |
| Build command | Leave empty; the deploy command installs Worker dependencies and runs the configured build hook |
| Deploy command | `uvx --from workers-py==1.17.10 pywrangler deploy` |
| Local preview command | `uvx --from workers-py==1.17.10 pywrangler dev` |

The root `wrangler.jsonc` defines the Worker as `prompty-api`; use that name for the Cloudflare Worker project. `worker.py` adapts the existing FastAPI endpoint to the Workers ASGI runtime. The build hook copies it to `.cloudflare/api/worker.py`, and Wrangler scans that isolated directory rather than the whole repository.

For a validation build that does not publish:

```bash
uvx --from workers-py==1.17.10 pywrangler deploy --dry-run
```

## Runtime configuration

`wrangler.jsonc` declares `LLM_PROVIDER` and `API_CORS_ORIGINS` as ordinary variables. Change `LLM_PROVIDER` there to match your provider. `keep_vars` also preserves additional dashboard-managed variables not declared in the file.

Configure `OPENAI_API_KEY`, `DEFAULT_MODEL`, and `OPENAI_BASE_URL` as encrypted **runtime secrets** in the Worker settings. These names are declared under `secrets.required`; their values stay out of `wrangler.jsonc`. A build-system environment variable or your local `.env` is not the deployed Worker's runtime secret. From a logged-in local CLI, use:

```bash
uvx --from workers-py==1.17.10 pywrangler secret put OPENAI_API_KEY
uvx --from workers-py==1.17.10 pywrangler secret put DEFAULT_MODEL
uvx --from workers-py==1.17.10 pywrangler secret put OPENAI_BASE_URL
```

Enter each value at its prompt. Do not put these values in `wrangler.jsonc` or commit them. If the model or URL already exists as a plaintext dashboard variable, replace that variable with an encrypted secret of the same name.

`API_CORS_ORIGINS` must contain the actual deployed UI origin when the UI is ready. The initial defaults permit local UI testing. A cloud Worker needs a publicly reachable provider endpoint; `localhost` would refer to the Worker, not your machine.

## Local preview

Copy `.dev.vars.example` to `.dev.vars`, fill in the provider key, model identifier, and base URL, and run the preview command from the repository root. `.dev.vars` is ignored by Git. The preview defaults to port 8787. Native local development with Uvicorn remains available via `make run_api`.

## Packaging and request lifecycle

Pywrangler installs third-party packages into `python_modules/`. Wrangler then runs `scripts/build_cloudflare_api.py`, which copies an explicit list of API source and YAML prompt resources into that directory. It excludes credentials, UI files, datasets, and evaluation results.

The Worker reads configuration from its runtime bindings. Each request gets an ASGI application and LLM settings scoped to the Workers request lifecycle. Its async client is reused within that request and closed on shutdown. Local Uvicorn continues to reuse its application-scoped client across requests.

Application imports are deferred until a request, because the OpenAI SDK uses randomness during import and Workers disallow it during the startup snapshot. The bundle dry run and local Worker endpoint have been verified with a mock provider; these checks do not publish the Worker or establish live-provider availability.

After the API is deployed, use its public URL as `NEXT_PUBLIC_API_BASE_URL` when building the UI. The UI's [deployment configuration](../ui/README.md#deployment-configuration) describes that separate step.
