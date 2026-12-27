from json import JSONDecodeError

from fastapi import APIRouter, HTTPException, Request
from openai import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError
from pydantic import ValidationError

from api.models.email_classification import EmailInput, EmailOutput
from app.features.email_classification import classify_async


router = APIRouter(tags=["Email classification"])


@router.post("/email-classification", response_model=EmailOutput)
async def email_classify(email: EmailInput, request: Request) -> EmailOutput:
    """Classify an email and summarize its main request."""
    try:
        output, _ = await classify_async(email.body, request.app.state.email_prompt, llm=request.app.state.llm)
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
