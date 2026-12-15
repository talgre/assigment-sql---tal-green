"""Asynchronous wrapper around the Gemini API with a timeout and retries on throttling."""

import asyncio
import logging
import random
import re
from typing import Protocol

from google import genai
from google.genai import errors, types

from . import config

logger = logging.getLogger(__name__)


class TextGenerator(Protocol):
    """Anything that can turn a prompt into text asynchronously.

    The explainer depends on this interface rather than on Gemini directly,
    which lets the tests plug in a fake generator.
    """

    async def generate(self, prompt: str) -> str: ...


class GeminiError(Exception):
    """Base class for errors raised by GeminiClient."""


class GeminiTimeoutError(GeminiError):
    """A request took longer than the configured timeout."""


class EmptyResponseError(GeminiError):
    """Gemini answered but the reply contained no text (e.g. it was blocked)."""


class GeminiClient:
    """Sends prompts to Gemini using the SDK's native async client."""

    def __init__(
        self,
        api_key: str,
        model: str = config.DEFAULT_MODEL,
        timeout: float = config.DEFAULT_TIMEOUT_SECONDS,
        max_retries: int = config.DEFAULT_MAX_RETRIES,
    ):
        # Retries are handled here, not by the SDK, so the SDK is told to try once.
        http_options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
        self._client = genai.Client(api_key=api_key, http_options=http_options)
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries

    async def generate(self, prompt: str) -> str:
        """Send one prompt and return the reply text.

        Throttling (429) and transient server errors (5xx) are retried with
        exponential back-off; other errors are raised to the caller.
        """
        for attempt in range(self.max_retries + 1):
            try:
                return await self._generate_once(prompt)
            except errors.APIError as error:
                if error.code not in config.RETRYABLE_STATUS_CODES or attempt == self.max_retries:
                    raise
                delay = retry_delay_seconds(error, attempt)
                logger.warning(
                    "Gemini returned %s, retrying in %.1fs (attempt %d of %d)",
                    error.code, delay, attempt + 1, self.max_retries,
                )
                await asyncio.sleep(delay)
        raise AssertionError("unreachable")  # the loop always returns or raises

    async def _generate_once(self, prompt: str) -> str:
        request = self._client.aio.models.generate_content(model=self.model, contents=prompt)
        try:
            response = await asyncio.wait_for(request, timeout=self.timeout)
        except asyncio.TimeoutError as error:
            raise GeminiTimeoutError(f"no reply from Gemini within {self.timeout:g}s") from error
        return parse_response_text(response)


def parse_response_text(response: types.GenerateContentResponse) -> str:
    """Pull the reply text out of a Gemini response, or explain why there is none."""
    text = response.text
    if text and text.strip():
        return text.strip()

    reason = "unknown reason"
    if response.prompt_feedback and response.prompt_feedback.block_reason:
        reason = f"prompt blocked: {response.prompt_feedback.block_reason}"
    elif response.candidates and response.candidates[0].finish_reason:
        reason = f"finish reason: {response.candidates[0].finish_reason}"
    raise EmptyResponseError(f"Gemini returned no text ({reason})")


def retry_delay_seconds(error: errors.APIError, attempt: int) -> float:
    """How long to wait before retrying a failed request.

    A 429 reply usually says how long to wait (a RetryInfo "retryDelay" like "17s");
    we honour that. Otherwise we back off exponentially, with a little jitter so
    concurrent requests don't all retry at the same instant.
    """
    server_delay = _server_retry_delay(error)
    if server_delay is not None:
        return min(server_delay, config.BACKOFF_MAX_SECONDS)

    backoff = config.BACKOFF_BASE_SECONDS * (2 ** attempt)
    return min(backoff, config.BACKOFF_MAX_SECONDS) + random.uniform(0, 1)


def _server_retry_delay(error: errors.APIError) -> float | None:
    """Read the retryDelay the server suggested, if any."""
    details = error.details if isinstance(error.details, dict) else {}
    for item in details.get("error", {}).get("details", []):
        if isinstance(item, dict) and str(item.get("@type", "")).endswith("RetryInfo"):
            match = re.fullmatch(r"(\d+(?:\.\d+)?)s", str(item.get("retryDelay", "")))
            if match:
                return float(match.group(1))
    return None
