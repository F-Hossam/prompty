# Prompty UI

Next.js email classification interface. The browser calls FastAPI; provider keys stay on the Python server.

Start the API from the project root:

```bash
.venv/bin/python -m uvicorn api.api:app --reload
```

Start the UI in another terminal:

```bash
cd ui
npm install
# Optional locally; defaults to http://localhost:8000.
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000. Enter an email or choose a sample, then select **Classify email**. Samples only fill the input. The category, summary, JSON view, and copy action use the API response. Editing input cancels a pending request and clears its result.

## Deployment configuration

The UI remains a static export in `out/`.

`ui/wrangler.jsonc` configures the existing `prompty-ui` Worker to serve the static export using Workers Static Assets. The root `wrangler.jsonc` configures the separate `prompty-api` Worker. No Pages project is needed.

Use these settings in the `prompty-ui` Worker build configuration:

| Setting | Value |
| --- | --- |
| Root directory | `ui` |
| Build command | `npm run build` |
| Deploy command | `npx wrangler deploy` |
| Local preview command (after building) | `npx wrangler dev` |

For a local validation build that does not deploy:

```bash
cd /home/hossam/Desktop/prompty/ui
npm run build
npx wrangler deploy --dry-run
```

The build token must authorize deployments to the `prompty-ui` Worker. Use `wrangler deploy`, rather than `wrangler pages deploy`.

- Set `NEXT_PUBLIC_API_BASE_URL` in the UI build environment to your deployed API origin (e.g. `https://api.example.com`). It is embedded at build time; rebuild after changing it.
- Set `API_CORS_ORIGINS` in the API environment to comma-separated allowed UI origins (e.g. `https://prompty.example.com`). Restart the API after changes.
- Defaults allow `http://localhost:3000` and `http://127.0.0.1:3000` locally.
- Keep provider credentials in API deployment secrets or the root `.env`. Never use `NEXT_PUBLIC_` for secrets.

## Verification

```bash
npm run typecheck
npm run build
npx playwright install chromium
npm test
```

Browser tests mock API responses and cover submissions, errors, retry, cancellation, JSON output, hydration, and responsive layouts. No model calls are made. To use an existing UI server: `PLAYWRIGHT_BASE_URL=http://localhost:3000 npm test`.
