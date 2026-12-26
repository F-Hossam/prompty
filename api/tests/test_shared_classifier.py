import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from api.config import LLM
from app.features import email_classification as feature


def response():
    return SimpleNamespace(
        output_text='{"category":"billing","summary":"Refund request"}',
        usage=SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15),
    )


class SharedClassifierTests(unittest.TestCase):
    @patch("api.config.OpenAI")
    def test_sync_calls_reuse_configured_client(self, constructor):
        llm = LLM(model="served-model", provider="ollama")
        constructor.return_value.responses.create.return_value = response()
        with patch.object(feature, "get_llm", return_value=llm):
            outputs = feature.classify(["First email", "Second email"], "Return JSON")
        constructor.assert_called_once()
        self.assertEqual(len(outputs), 2)
        for call in constructor.return_value.responses.create.call_args_list:
            self.assertEqual(call.kwargs["model"], "served-model")
        llm.close()
        constructor.return_value.close.assert_called_once()

    @patch("api.config.AsyncOpenAI")
    def test_async_calls_reuse_client_on_one_loop_and_close_at_shutdown(self, constructor):
        llm = LLM(model="served-model", provider="ollama")
        client = constructor.return_value
        client.responses.create = AsyncMock(return_value=response())
        client.close = AsyncMock()
        with patch.object(feature, "get_llm", return_value=llm), asyncio.Runner() as runner:
            first, _ = runner.run(feature.classify_async("First email", "Return JSON"))
            second, _ = runner.run(feature.classify_async("Second email", "Return JSON"))
            client.close.assert_not_called()
            runner.run(llm.aclose())
        constructor.assert_called_once()
        self.assertEqual(first["category"], "billing")
        self.assertEqual(second["category"], "billing")
        self.assertEqual(client.responses.create.await_count, 2)
        client.close.assert_awaited_once()
        for call in client.responses.create.call_args_list:
            self.assertEqual(call.kwargs["model"], "served-model")

    @patch("api.config.AsyncOpenAI")
    @patch("api.config.OpenAI")
    def test_shutdown_does_not_create_unused_clients(self, sync_constructor, async_constructor):
        llm = LLM(model="served-model", provider="ollama")
        asyncio.run(llm.aclose())
        sync_constructor.assert_not_called()
        async_constructor.assert_not_called()
