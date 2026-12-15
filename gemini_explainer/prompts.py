"""Build the prompt that asks Gemini to explain a single slide."""

from .pptx_parser import SlideContent

PROMPT_TEMPLATE = """\
You are a patient teaching assistant in an introductory software development course.
A student is reading the lecturer's slides and can't follow them on their own.

Explain the slide below as if teaching a beginner software developer:
- Start with one sentence saying what the slide is about.
- Explain every term and idea on the slide in plain language.
- Add a short, concrete example (a few lines of Python if it helps).
- If the slide is only a title or agenda, briefly say what the lecture will likely cover.
- Keep it under 250 words. Use plain text, no Markdown headings.

Presentation: {presentation_name}
Slide {slide_number}

Slide Title: {title}

Content:
{body}
"""

NO_TITLE = "(no title)"
NO_BODY = "(no other text on this slide)"


def build_prompt(slide: SlideContent, presentation_name: str) -> str:
    """Return the full prompt for one slide."""
    return PROMPT_TEMPLATE.format(
        presentation_name=presentation_name,
        slide_number=slide.number,
        title=slide.title or NO_TITLE,
        body="\n".join(slide.body) or NO_BODY,
    )
