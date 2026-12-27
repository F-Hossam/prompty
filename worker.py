"""Cloudflare-only entrypoint; local development continues using api.api:app."""

from workers import WorkerEntrypoint, asgi

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        # The OpenAI SDK uses randomness during import. Workers prohibit that
        # during the startup snapshot, so load application modules in request scope.
        from api.api import create_app
        from api.config import LLM

        settings = LLM.from_bindings(self.env)
        origins = (getattr(self.env, "API_CORS_ORIGINS", None) or "").split(",")
        # Workers drive ASGI startup/shutdown per request. Keep clients scoped
        # to that lifecycle so concurrent requests cannot close each other's pool.
        app = create_app(llm=settings, allowed_origins=[o.strip() for o in origins if o.strip()])
        return await asgi.fetch(app, request, self.env, self.ctx)
