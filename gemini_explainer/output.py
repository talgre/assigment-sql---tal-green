"""Decide where the results go and write them as JSON."""

import json
from pathlib import Path

from . import config
from .explainer import SlideExplanation


def output_path_for(pptx_path: str | Path, output_dir: str | Path | None = None) -> Path:
    """Same base name as the presentation, with a .json extension.

    By default the file goes next to the presentation; `output_dir` overrides the folder.
    """
    pptx_path = Path(pptx_path)
    folder = Path(output_dir) if output_dir is not None else pptx_path.parent
    return folder / pptx_path.with_suffix(config.OUTPUT_EXTENSION).name


def save_explanations(explanations: list[SlideExplanation], path: Path) -> None:
    """Write the list of explanations to `path` as pretty-printed UTF-8 JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [explanation.to_dict() for explanation in explanations]
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
