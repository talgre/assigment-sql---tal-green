"""Explain all slides of a presentation concurrently."""

import asyncio
import logging
from dataclasses import asdict, dataclass

from .gemini_client import TextGenerator
from .pptx_parser import SlideContent
from .prompts import build_prompt

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SlideExplanation:
    """The result for one slide: either an explanation or the error that prevented it."""

    slide_number: int
    title: str | None
    explanation: str | None
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


async def explain_slides(
    slides: list[SlideContent],
    generator: TextGenerator,
    presentation_name: str,
    concurrency: int,
) -> list[SlideExplanation]:
    """Ask the generator to explain every slide, running up to `concurrency` requests at once.

    A failure on one slide is logged and recorded in its result; it never stops the others.
    Results come back in slide order.
    """
    semaphore = asyncio.Semaphore(concurrency)

    async def explain_with_limit(slide: SlideContent) -> SlideExplanation:
        async with semaphore:
            return await _explain_slide(slide, generator, presentation_name)

    return list(await asyncio.gather(*(explain_with_limit(slide) for slide in slides)))


async def _explain_slide(
    slide: SlideContent, generator: TextGenerator, presentation_name: str
) -> SlideExplanation:
    prompt = build_prompt(slide, presentation_name)
    logger.info("Explaining slide %d", slide.number)
    try:
        explanation = await generator.generate(prompt)
    except Exception as error:  # noqa: BLE001 - one bad slide must not crash the whole run
        message = f"{type(error).__name__}: {error}"
        logger.error("Slide %d failed: %s", slide.number, message)
        return SlideExplanation(slide.number, slide.title, explanation=None, error=message)

    logger.info("Slide %d done", slide.number)
    return SlideExplanation(slide.number, slide.title, explanation=explanation)
