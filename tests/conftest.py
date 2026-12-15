"""Shared test fixtures."""

import sys
from pathlib import Path

import pytest

# Paths are relative to this file, so the tests work from any working directory.
TESTS_DIR = Path(__file__).parent
PROJECT_ROOT = TESTS_DIR.parent
DEMO_PPTX = TESTS_DIR / "data" / "demo.pptx"

# Let `import gemini_explainer` work without installing the package.
sys.path.insert(0, str(PROJECT_ROOT))


class FakeGenerator:
    """Stands in for Gemini: answers instantly and remembers the prompts it saw."""

    def __init__(self, fail_on: str | None = None):
        self.prompts: list[str] = []
        self.fail_on = fail_on

    async def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if self.fail_on and self.fail_on in prompt:
            raise RuntimeError("simulated Gemini failure")
        return f"Fake explanation #{len(self.prompts)}"


@pytest.fixture
def demo_pptx() -> Path:
    return DEMO_PPTX


@pytest.fixture
def fake_generator() -> FakeGenerator:
    return FakeGenerator()
