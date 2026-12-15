"""Unit tests for text extraction, sanitizing, prompts and output paths."""

from pathlib import Path

from gemini_explainer.output import output_path_for
from gemini_explainer.pptx_parser import extract_slides
from gemini_explainer.prompts import build_prompt
from gemini_explainer.text_utils import sanitize_text


def test_sanitize_collapses_weird_whitespace():
    messy = "  A function  that   calls\titself.​ \n\n\vBase case\r\n"
    assert sanitize_text(messy) == "A function that calls itself.\nBase case"


def test_sanitize_handles_empty_input():
    assert sanitize_text("") == ""
    assert sanitize_text(" \t\n\v ") == ""


def test_extract_skips_slides_without_text(demo_pptx):
    numbers = [slide.number for slide in extract_slides(demo_pptx)]
    assert numbers == [1, 2, 4, 5, 6]


def test_extract_cleans_title_and_body(demo_pptx):
    slide = extract_slides(demo_pptx)[1]
    assert slide.title == "What is Recursion?"
    assert slide.body == [
        "A function that calls itself.\nBase case\nand recursive case\n"
        "Every call gets its own stack frame"
    ]


def test_extract_reads_tables_and_groups(demo_pptx):
    slides = {slide.number: slide for slide in extract_slides(demo_pptx)}
    assert "Memory | Uses the call stack | Constant" in slides[5].body
    assert "factorial(0) → 1" in slides[6].body


def test_prompt_contains_slide_text(demo_pptx):
    slide = extract_slides(demo_pptx)[0]
    prompt = build_prompt(slide, "demo.pptx")
    assert "beginner software developer" in prompt
    assert "Slide Title: Introduction to Recursion" in prompt
    assert "Software Development 101" in prompt


def test_output_path_uses_presentation_name():
    assert output_path_for(Path("slides/lecture 7.pptx")) == Path("slides/lecture 7.json")
    assert output_path_for(Path("a/b.pptx"), "out") == Path("out/b.json")
