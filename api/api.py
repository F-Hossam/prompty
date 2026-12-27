from contextlib import asynccontextmanager
from pathlib import Path
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from api.config import LLM, get_llm
from api.routers.email_classification import router as email_classification_router
from app.features.email_classification import load_prompt


def create_app(llm: LLM | None = None, allowed_origins: list[str] | None = None) -> FastAPI:
    """Build the local API or a request-scoped Cloudflare ASGI application."""
    if allowed_origins is None:
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
        allowed_origins = [origin.strip() for origin in os.getenv(
            "API_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",") if origin.strip()]

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        prompt_path = Path(__file__).resolve().parents[1] / "app" / "prompts" / "email_classification" / "second.yml"
        _, app.state.email_prompt = load_prompt(prompt_path)
        app.state.llm = llm if llm is not None else get_llm()
        try:
            yield
        finally:
            await app.state.llm.aclose()
            if llm is None:
                get_llm.cache_clear()

    application = FastAPI(title="Prompty API", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware, allow_origins=allowed_origins, allow_methods=["POST"],
        allow_headers=["Content-Type"], expose_headers=["Retry-After"],
    )
    application.include_router(email_classification_router)
    return application


app = create_app()
