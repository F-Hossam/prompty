import unittest
from types import SimpleNamespace
from unittest.mock import patch

from api.config import LLM, get_llm


class LLMConfigTests(unittest.TestCase):
    def tearDown(self):
        get_llm.cache_clear()

    def test_local_ollama_defaults(self):
        llm = LLM(model="local-model", provider="ollama")
        self.assertEqual(llm.api_key, "ollama")
        self.assertEqual(llm.base_url, "http://localhost:11434/v1/")

    @patch("api.config.load_dotenv")
    def test_worker_bindings_do_not_load_local_environment(self, load_dotenv):
        llm = LLM.from_bindings(SimpleNamespace(
            LLM_PROVIDER="openai-compatible", DEFAULT_MODEL="served-model",
            OPENAI_API_KEY="worker-secret", OPENAI_BASE_URL="https://model.example/v1",
        ))
        self.assertEqual(llm.model, "served-model")
        self.assertEqual(llm.api_key, "worker-secret")
        self.assertEqual(llm.base_url, "https://model.example/v1")
        self.assertNotIn("worker-secret", repr(llm))
        load_dotenv.assert_not_called()

    def test_remote_ollama_keeps_credentials(self):
        llm = LLM(model="local-model", provider="ollama", api_key="test-key",
                  base_url="https://models.example/v1/")
        self.assertEqual(llm.api_key, "test-key")
        self.assertEqual(llm.base_url, "https://models.example/v1/")
        self.assertNotIn("test-key", repr(llm))

    @patch("api.config.OpenAI")
    def test_openai_uses_default_endpoint(self, client):
        llm = LLM(model="hosted-model", api_key="test-key")
        self.assertEqual(llm.provider, "openai")
        self.assertIsNone(llm.base_url)
        llm.client
        client.assert_called_once_with(api_key="test-key", base_url=None,
                                       timeout=120.0, max_retries=2)

    def test_missing_hosted_key_and_invalid_settings(self):
        for kwargs in [
            {"model": "hosted-model"},
            {"model": "", "provider": "ollama"},
            {"model": "model", "provider": "unsupported"},
            {"model": "model", "provider": "openai-compatible", "api_key": "test-key"},
            {"model": "model", "provider": "ollama", "base_url": "http://localhost:11434/api/"},
        ]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                LLM(**kwargs)

    @patch("api.config.AsyncOpenAI")
    @patch("api.config.OpenAI")
    def test_clients_are_lazy_reused_and_receive_settings(self, sync_client, async_client):
        llm = LLM(model="hosted-model", api_key="test-key", provider="openai-compatible",
                  base_url="https://models.example/v1/")
        sync_client.assert_not_called()
        async_client.assert_not_called()
        self.assertIs(llm.client, llm.client)
        self.assertIs(llm.async_client, llm.async_client)
        settings = {"api_key": "test-key", "base_url": "https://models.example/v1/",
                    "timeout": 120.0, "max_retries": 2}
        sync_client.assert_called_once_with(**settings)
        async_client.assert_called_once_with(**settings)

    @patch("api.config.load_dotenv")
    def test_environment_and_shared_configuration(self, load_dotenv):
        with patch.dict("os.environ", {"LLM_PROVIDER": "ollama", "DEFAULT_MODEL": "test-model"}, clear=True):
            get_llm.cache_clear()
            llm = get_llm()
            self.assertIs(llm, get_llm())
            self.assertEqual(llm.model, "test-model")
            self.assertEqual(llm.provider, "ollama")
            self.assertEqual(llm.api_key, "ollama")
            load_dotenv.assert_called_once()


if __name__ == "__main__":
    unittest.main()
