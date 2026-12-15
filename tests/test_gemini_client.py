"""Unit tests for the Gemini client's retry, timeout and response handling (no network)."""

import asyncio
from types import SimpleNamespace

import pytest
from google.genai import errors

from gemini_explainer import gemini_client
from gemini_explainer.gemini_client import (
    EmptyResponseError,
    GeminiClient,
    GeminiTimeoutError,
    parse_response_text,
    retry_delay_seconds,
)


def make_api_error(code: int, retry_delay: str | None = None) -> errors.APIError:
    details = [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": retry_delay}]
    body = {"error": {"code": code, "message": "x", "status": "X",
                      "details": details if retry_delay else []}}
    return errors.APIError(code, body)


class ScriptedModels:
    """Replaces client.aio.models: replays a list of exceptions/results in order."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    async def generate_content(self, **_kwargs):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        if outcome == "hang":
            await asyncio.sleep(10)
        return SimpleNamespace(text=outcome, prompt_feedback=None, candidates=None)


def client_with(models: ScriptedModels, **kwargs) -> GeminiClient:
    client = GeminiClient(api_key="test-key", **kwargs)
    client._client = SimpleNamespace(aio=SimpleNamespace(models=models))
    return client


@pytest.fixture(autouse=True)
def no_real_sleep(monkeypatch):
    async def instant_sleep(_seconds):
        return None
    monkeypatch.setattr(gemini_client.asyncio, "sleep", instant_sleep)


def test_retries_after_429_then_succeeds():
    models = ScriptedModels(make_api_error(429, "3s"), "  An answer  ")
    assert asyncio.run(client_with(models).generate("p")) == "An answer"
    assert models.calls == 2


def test_gives_up_after_max_retries():
    models = ScriptedModels(*[make_api_error(429)] * 3)
    with pytest.raises(errors.APIError):
        asyncio.run(client_with(models, max_retries=2).generate("p"))
    assert models.calls == 3


def test_does_not_retry_client_errors():
    models = ScriptedModels(make_api_error(400), "unused")
    with pytest.raises(errors.APIError):
        asyncio.run(client_with(models).generate("p"))
    assert models.calls == 1


def test_timeout_raises_gemini_timeout_error(monkeypatch):
    monkeypatch.undo()  # the slow request needs the real asyncio.sleep
    models = ScriptedModels("hang")
    with pytest.raises(GeminiTimeoutError):
        asyncio.run(client_with(models, timeout=0.05).generate("p"))


def test_retry_delay_prefers_server_hint():
    assert retry_delay_seconds(make_api_error(429, "17s"), attempt=0) == 17.0


def test_retry_delay_backs_off_exponentially():
    first = retry_delay_seconds(make_api_error(503), attempt=0)
    third = retry_delay_seconds(make_api_error(503), attempt=2)
    assert 2 <= first < 3
    assert 8 <= third < 9


def test_empty_response_raises():
    blocked = SimpleNamespace(
        text=None,
        prompt_feedback=SimpleNamespace(block_reason="SAFETY"),
        candidates=None,
    )
    with pytest.raises(EmptyResponseError, match="SAFETY"):
        parse_response_text(blocked)
