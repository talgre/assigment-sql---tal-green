"""Extract the text of every slide in a .pptx file using python-pptx."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.shapes.base import BaseShape

from .text_utils import sanitize_text


@dataclass(frozen=True)
class SlideContent:
    """The cleaned-up text of one slide."""

    number: int  # 1-based, matching what PowerPoint shows
    title: str | None
    body: list[str]

    @property
    def has_text(self) -> bool:
        return bool(self.title or self.body)


def extract_slides(pptx_path: str | Path) -> list[SlideContent]:
    """Return the text of every slide that has any, in slide order.

    Slides with no text at all (e.g. image-only slides) are skipped.
    """
    presentation = Presentation(str(pptx_path))
    slides = []
    for number, slide in enumerate(presentation.slides, start=1):
        content = _parse_slide(number, slide)
        if content.has_text:
            slides.append(content)
    return slides


def _parse_slide(number: int, slide) -> SlideContent:
    """Split a slide into its title and the text of every other shape."""
    title_shape = slide.shapes.title
    title = sanitize_text(title_shape.text_frame.text) if title_shape is not None else ""

    body = []
    for shape in slide.shapes:
        if title_shape is not None and shape.shape_id == title_shape.shape_id:
            continue
        body.extend(_texts_from_shape(shape))

    return SlideContent(number=number, title=title or None, body=body)


def _texts_from_shape(shape: BaseShape) -> Iterator[str]:
    """Yield the cleaned text of a shape, looking inside groups and tables."""
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for child in shape.shapes:
            yield from _texts_from_shape(child)
        return

    if getattr(shape, "has_table", False) and shape.has_table:
        yield from _texts_from_table(shape.table)
        return

    if shape.has_text_frame:
        text = sanitize_text(shape.text_frame.text)
        if text:
            yield text


def _texts_from_table(table) -> Iterator[str]:
    """Yield each table row as one line, with cells separated by ' | '."""
    for row in table.rows:
        cells = [sanitize_text(cell.text) for cell in row.cells]
        cells = [cell.replace("\n", " ") for cell in cells if cell]
        if cells:
            yield " | ".join(cells)
