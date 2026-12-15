"""Generate tests/data/demo.pptx, the small lecture used by the system test.

The deck deliberately includes the awkward cases the explainer must handle:
messy whitespace, a soft line break, an empty slide, a table and a grouped shape.

Run from the project root:  python scripts/create_demo_pptx.py
"""

from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "tests" / "data" / "demo.pptx"

TITLE_LAYOUT, TITLE_AND_CONTENT_LAYOUT, TITLE_ONLY_LAYOUT, BLANK_LAYOUT = 0, 1, 5, 6


def add_title_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[TITLE_LAYOUT])
    slide.shapes.title.text = "Introduction to Recursion"
    slide.placeholders[1].text = "Software Development 101 – Lecture 7"


def add_bullets_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[TITLE_AND_CONTENT_LAYOUT])
    slide.shapes.title.text = "  What   is Recursion?  "
    body = slide.placeholders[1].text_frame
    body.text = "A function  that   calls\titself."
    for line in ("Base case\vand recursive case", "", "Every call gets its own​ stack frame"):
        body.add_paragraph().text = line


def add_empty_slide(prs: Presentation) -> None:
    """A slide with a decorative shape but no text: the explainer must skip it."""
    slide = prs.slides.add_slide(prs.slide_layouts[BLANK_LAYOUT])
    slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(3), Inches(2), Inches(3), Inches(3))


def add_code_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[TITLE_ONLY_LAYOUT])
    slide.shapes.title.text = "Example: Factorial"
    box = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(3))
    box.text_frame.text = "def factorial(n):"
    for line in ("    if n == 0:", "        return 1", "    return n * factorial(n - 1)"):
        box.text_frame.add_paragraph().text = line
    for paragraph in box.text_frame.paragraphs:
        paragraph.runs[0].font.name = "Consolas"
        paragraph.runs[0].font.size = Pt(18)


def add_table_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[TITLE_ONLY_LAYOUT])
    slide.shapes.title.text = "Recursion vs. Iteration"
    rows = [
        ("", "Recursion", "Iteration"),
        ("Memory", "Uses the call stack", "Constant"),
        ("Readability", "Natural for trees", "Natural for lists"),
    ]
    table = slide.shapes.add_table(len(rows), 3, Inches(1), Inches(2), Inches(8), Inches(2)).table
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            table.cell(r, c).text = value


def add_group_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[TITLE_ONLY_LAYOUT])
    slide.shapes.title.text = "The Call Stack"
    group = slide.shapes.add_group_shape()
    for i, label in enumerate(("factorial(3)", "factorial(2)", "factorial(1)", "factorial(0) → 1")):
        box = group.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(3), Inches(1.8 + i * 0.9), Inches(4), Inches(0.8)
        )
        box.text_frame.text = label


def main() -> None:
    prs = Presentation()
    add_title_slide(prs)
    add_bullets_slide(prs)
    add_empty_slide(prs)
    add_code_slide(prs)
    add_table_slide(prs)
    add_group_slide(prs)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT_PATH)
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
