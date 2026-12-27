import unittest
from json import JSONDecodeError
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient
from openai import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

from api.api import app, create_app


class EmailEndpointTests(unittest.TestCase):
    def setUp(self):
        self.settings = patch("api.api.get_llm")
        get_llm = self.settings.start()
        self.addCleanup(self.settings.stop)
        self.llm = SimpleNamespace(aclose=AsyncMock())
        get_llm.return_value = self.llm
        self.classifier = patch("api.routers.email_classification.classify_async", new_callable=AsyncMock)
        self.classify = self.classifier.start()
        self.addCleanup(self.classifier.stop)

    def test_returns_only_validated_public_fields_and_closes_shared_clients(self):
        self.classify.return_value = ({
            "category": "billing", "summary": "Requests a duplicate-charge refund.",
            "input": "internal prompt", "model_name": "internal model",
        }, None)
        with TestClient(app) as client:
            response = client.post("/email-classification", json={"body": "Refund the duplicate charge."})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {
                "category": "billing", "summary": "Requests a duplicate-charge refund.",
            })
            email, prompt = self.classify.await_args.args
            self.assertEqual(email, "Refund the duplicate charge.")
            self.assertIn("email classification engine", prompt)
            self.assertIn("Email: Hi, I noticed two charges", prompt)
            self.llm.aclose.assert_not_awaited()
        self.llm.aclose.assert_awaited_once()

    def test_rejects_invalid_requests_before_calling_model(self):
        with TestClient(app) as client:
            for body in ({}, {"body": ""}, {"body": "   "}, {"body": 123},
                         {"body": "a" * 20001}):
                with self.subTest(body_length=len(str(body))):
                    self.assertEqual(client.post("/email-classification", json=body).status_code, 422)
        self.classify.assert_not_awaited()

    def test_frontend_cors_preflight(self):
        with TestClient(app) as client:
            response = client.options("/email-classification", headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            })
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["access-control-allow-origin"], "http://localhost:3000")
            rejected = client.options("/email-classification", headers={
                "Origin": "https://unconfigured.example",
                "Access-Control-Request-Method": "POST",
            })
            self.assertNotIn("access-control-allow-origin", rejected.headers)

    def test_worker_app_uses_injected_settings_and_origin(self):
        settings = SimpleNamespace(aclose=AsyncMock())
        self.classify.return_value = ({"category": "general", "summary": "A question."}, None)
        worker_app = create_app(llm=settings, allowed_origins=["https://ui.example"])
        with TestClient(worker_app) as client:
            response = client.post("/email-classification", json={"body": "Hello"},
                                   headers={"Origin": "https://ui.example"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["access-control-allow-origin"], "https://ui.example")
            self.assertIs(self.classify.await_args.kwargs["llm"], settings)
            settings.aclose.assert_not_awaited()
        settings.aclose.assert_awaited_once()
        self.llm.aclose.assert_not_awaited()

    def test_rejects_malformed_model_responses(self):
        with TestClient(app) as client:
            for output in ({"category": "unknown", "summary": "Test"},
                           {"category": "billing"}, {"category": "billing", "summary": " "}):
                self.classify.return_value = (output, None)
                response = client.post("/email-classification", json={"body": "Test"})
                self.assertEqual(response.status_code, 502)
            self.classify.side_effect = JSONDecodeError("Invalid JSON", "", 0)
            self.assertEqual(client.post("/email-classification", json={"body": "Test"}).status_code, 502)

    def test_maps_provider_errors_without_exposing_provider_details(self):
        request = httpx.Request("POST", "https://model.example/v1/responses")
        errors = [
            (APITimeoutError(request=request), 504),
            (APIConnectionError(request=request), 503),
            (RateLimitError("private provider detail", response=httpx.Response(429, request=request), body=None), 429),
            (APIStatusError("private provider detail", response=httpx.Response(401, request=request), body=None), 502),
        ]
        with TestClient(app) as client:
            for error, status in errors:
                with self.subTest(error=type(error).__name__):
                    self.classify.side_effect = error
                    response = client.post("/email-classification", json={"body": "Test"})
                    self.assertEqual(response.status_code, status)
                    self.assertNotIn("private provider detail", response.text)

    def test_rate_limit_preserves_retry_after_when_available(self):
        request = httpx.Request("POST", "https://model.example/v1/responses")
        with TestClient(app) as client:
            for headers in ({"Retry-After": "30"}, {}):
                self.classify.side_effect = RateLimitError(
                    "private provider detail",
                    response=httpx.Response(429, request=request, headers=headers), body=None,
                )
                response = client.post("/email-classification", json={"body": "Test"},
                                       headers={"Origin": "http://localhost:3000"})
                self.assertEqual(response.status_code, 429)
                self.assertIn("request limit", response.json()["detail"])
                self.assertEqual(response.headers.get("retry-after"), headers.get("Retry-After"))
                self.assertIn("Retry-After", response.headers["access-control-expose-headers"])


if __name__ == "__main__":
    unittest.main()
