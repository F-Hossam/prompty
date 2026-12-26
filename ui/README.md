# Prompty UI

Static Next.js interface for the email classification feature. No authentication, API calls, or AI inference are included.

```bash
cd ui
npm install
npm run dev
```

Open http://localhost:3000. The email workspace is also available at `/email-classification/`.

The four sample emails and their example results are local fixtures. Choosing a sample updates its preview. Editing an email clears the result; custom email classification is disabled until an API is connected. The JSON view and copy action work locally.

```bash
npm run typecheck
npm run build
```

The production build exports static files to `out/`. Serve that directory with a static file server. No environment variables or Python server are needed.

Browser checks cover sample selection, JSON output, custom-input handling, and layouts at 375px, 768px, and 1440px:

```bash
npx playwright install chromium
npm test
```
