"""System tests: run the whole script on the demo presentation and check the JSON output."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import DEMO_PPTX, PROJECT_ROOT, FakeGenerator
from gemini_explainer.cli import EXIT_OK, main

SLIDES_WITH_TEXT = 5  # demo.pptx has 6 slides; slide 3 has no text and must be skipped


def test_creates_json_next_to_presentation(tmp_path, fake_generator):
    pptx = shutil.copy(DEMO_PPTX, tmp_path / "demo.pptx")

    exit_code = main([str(pptx)], generator=fake_generator)

    output = tmp_path / "demo.json"
    assert exit_code == EXIT_OK
    assert output.is_file()
    results = json.loads(output.read_text(encoding="utf-8"))
    assert [r["slide_number"] for r in results] == [1, 2, 4, 5, 6]
    assert all(r["explanation"] and r["error"] is None for r in results)
    assert len(fake_generator.prompts) == SLIDES_WITH_TEXT


def test_output_dir_option(tmp_path, fake_generator):
    exit_code = main([str(DEMO_PPTX), "--output-dir", str(tmp_path)], generator=fake_generator)

    assert exit_code == EXIT_OK
    assert (tmp_path / "demo.json").is_file()


def test_failed_slide_is_recorded_without_crashing(tmp_path):
    generator = FakeGenerator(fail_on="Recursion vs. Iteration")

    exit_code = main([str(DEMO_PPTX), "-o", str(tmp_path)], generator=generator)

    results = json.loads((tmp_path / "demo.json").read_text(encoding="utf-8"))
    assert exit_code == EXIT_OK
    failed = [r for r in results if r["error"]]
    assert [r["slide_number"] for r in failed] == [5]
    assert failed[0]["explanation"] is None
    assert sum(1 for r in results if r["explanation"]) == SLIDES_WITH_TEXT - 1


def test_missing_file_returns_error(tmp_path, fake_generator):
    assert main([str(tmp_path / "nope.pptx")], generator=fake_generator) != EXIT_OK


@pytest.mark.skipif(not os.environ.get("GEMINI_API_KEY"), reason="needs GEMINI_API_KEY")
def test_real_gemini_end_to_end(tmp_path):
    """Runs explain.py as a real process against the live Gemini API."""
    demo_relative = DEMO_PPTX.relative_to(PROJECT_ROOT)

    result = subprocess.run(
        [sys.executable, "explain.py", str(demo_relative), "--output-dir", str(tmp_path)],
        cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=600,
    )

    assert result.returncode == EXIT_OK, result.stderr
    results = json.loads((tmp_path / "demo.json").read_text(encoding="utf-8"))
    assert len(results) == SLIDES_WITH_TEXT


def test_exit_code_signals_when_every_slide_failed(tmp_path):
    generator = FakeGenerator(fail_on="Slide")  # every prompt contains "Slide"

    exit_code = main([str(DEMO_PPTX), "-o", str(tmp_path)], generator=generator)

    assert exit_code != EXIT_OK
    assert (tmp_path / "demo.json").is_file()  # partial results are still saved
