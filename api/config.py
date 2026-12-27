from dataclasses import dataclass, field
from functools import cached_property, lru_cache
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from openai import AsyncOpenAI, OpenAI


@dataclass(frozen=True)
class LLM:
    """Configuration and clients for an OpenAI-compatible model endpoint."""

    model: str
    api_key: str | None = field(default=None, repr=False)
    base_url: str | None = None
    provider: Literal["openai", "ollama", "openai-compatible"] = "openai"
    timeout: float = 120.0
    max_retries: int = 2

    def __post_init__(self):
        if self.provider not in {"openai", "ollama", "openai-compatible"}:
            raise ValueError("LLM_PROVIDER must be openai, ollama, or openai-compatible")
        if not self.model.strip():
            raise ValueError("DEFAULT_MODEL must contain the served model name")
        if self.provider == "ollama":
            # Local Ollama ignores authentication, but the OpenAI SDK requires a value.
            if not self.api_key:
                object.__setattr__(self, "api_key", "ollama")
            if not self.base_url:
                object.__setattr__(self, "base_url", "http://localhost:11434/v1/")
        elif not self.api_key or not self.api_key.strip():
            raise ValueError("OPENAI_API_KEY is required for hosted providers")
        if self.provider == "openai-compatible" and not self.base_url:
            raise ValueError("OPENAI_BASE_URL is required for openai-compatible providers")
        if self.provider == "ollama" and self.base_url.rstrip("/").endswith("/api"):
            raise ValueError("Use Ollama's OpenAI-compatible /v1/ URL, not /api/")

    @classmethod
    def from_env(cls) -> "LLM":
        load_dotenv(Path(__file__).resolve().parents[1] / ".env")
        return cls(
            model=os.getenv("DEFAULT_MODEL", "").strip(),
            api_key=os.getenv("OPENAI_API_KEY", "").strip() or None,
            base_url=os.getenv("OPENAI_BASE_URL", "").strip() or None,
            provider=os.getenv("LLM_PROVIDER", "openai").strip().lower(),
        )

    @classmethod
    def from_bindings(cls, bindings) -> "LLM":
        """Read Worker runtime bindings directly, without loading a local .env."""
        return cls(
            model=(getattr(bindings, "DEFAULT_MODEL", None) or "").strip(),
            api_key=(getattr(bindings, "OPENAI_API_KEY", None) or "").strip() or None,
            base_url=(getattr(bindings, "OPENAI_BASE_URL", None) or "").strip() or None,
            provider=(getattr(bindings, "LLM_PROVIDER", None) or "openai").strip().lower(),
        )

    @cached_property
    def client(self) -> OpenAI:
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout,
            max_retries=self.max_retries,
        )

    @cached_property
    def async_client(self) -> AsyncOpenAI:
        return AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout,
            max_retries=self.max_retries,
        )

    def close(self) -> None:
        """Close the synchronous client if it has been created."""
        client = self.__dict__.get("client")
        if client is not None:
            client.close()

    async def aclose(self) -> None:
        """Close created clients at shutdown, on the async client's event loop."""
        try:
            client = self.__dict__.get("async_client")
            if client is not None:
                await client.close()
        finally:
            self.close()


@lru_cache(maxsize=1)
def get_llm() -> LLM:
    return LLM.from_env()
