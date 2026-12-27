from contextlib import asynccontextmanager
from json import JSONDecodeError
from pathlib import Path
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError
from pydantic import ValidationError

from api.config import get_llm
from api.models.email_classification import EmailInput, EmailOutput
from app.features.email_classification import classify_async, load_prompt


@asynccontextmanager
async def lifespan(app: FastAPI):
    prompt_path = Path(__file__).resolve().parents[1] / "app" / "prompts" / "email_classification" / "second.yml"
    _, app.state.email_prompt = load_prompt(prompt_path)
    llm = get_llm()
    try:
        yield
    finally:
        await llm.aclose()
        get_llm.cache_clear()


app = FastAPI(title="Prompty API", lifespan=lifespan)
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv(
        "API_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",") if origin.strip()],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After"],
)


@app.post("/email-classification", response_model=EmailOutput, tags=["Email classification"])
async def email_classify(email: EmailInput, request: Request) -> EmailOutput:
    """Classify an email and summarize its main request."""
    try:
        output, _ = await classify_async(email.body, request.app.state.email_prompt)
        return EmailOutput.model_validate(output)
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="The model request timed out. Please try again.") from exc
    except RateLimitError as exc:
        retry_after = exc.response.headers.get("Retry-After")
        raise HTTPException(
            status_code=429,
            detail="The model request limit has been reached. Please try again later.",
            headers={"Retry-After": retry_after} if retry_after else None,
        ) from exc
    except APIConnectionError as exc:
        raise HTTPException(status_code=503, detail="The model service is unavailable.") from exc
    except APIStatusError as exc:
        raise HTTPException(status_code=502, detail="The model service could not complete the request.") from exc
    except (JSONDecodeError, ValidationError, TypeError) as exc:
        raise HTTPException(status_code=502, detail="The model returned an invalid classification.") from exc
