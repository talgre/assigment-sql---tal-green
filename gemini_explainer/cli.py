"""Command-line interface: python explain.py lecture.pptx [options]"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

from . import config
from .explainer import SlideExplanation, explain_slides
from .gemini_client import GeminiClient, TextGenerator
from .output import output_path_for, save_explanations
from .pptx_parser import extract_slides

logger = logging.getLogger("gemini_explainer")

EXIT_OK = 0
EXIT_ERROR = 1  # bad input, missing API key, or every slide failed


def main(argv: list[str] | None = None, generator: TextGenerator | None = None) -> int:
    """Run the explainer and return a process exit code.

    `generator` replaces the real Gemini client; the tests use it to run offline.
    """
    args = build_parser().parse_args(argv)
    configure_logging(args.verbose)

    pptx_path = Path(args.pptx)
    if not pptx_path.is_file():
        logger.error("File not found: %s", pptx_path)
        return EXIT_ERROR
    if pptx_path.suffix.lower() != ".pptx":
        logger.error("Expected a .pptx file, got: %s", pptx_path.name)
        return EXIT_ERROR

    if generator is None:
        api_key = os.environ.get(config.API_KEY_ENV_VAR)
        if not api_key:
            logger.error("Set the %s environment variable to your Gemini API key.",
                         config.API_KEY_ENV_VAR)
            return EXIT_ERROR
        generator = GeminiClient(api_key, args.model, args.timeout, args.max_retries)

    try:
        slides = extract_slides(pptx_path)
    except Exception as error:  # python-pptx raises several types for corrupt files
        logger.error("Could not read %s: %s", pptx_path.name, error)
        return EXIT_ERROR

    if not slides:
        logger.warning("No slide in %s contains text; writing an empty list.", pptx_path.name)
    else:
        logger.info("Found %d slides with text in %s", len(slides), pptx_path.name)

    explanations = asyncio.run(
        explain_slides(slides, generator, pptx_path.name, args.concurrency)
    )

    output_path = output_path_for(pptx_path, args.output_dir)
    save_explanations(explanations, output_path)
    log_summary(explanations, output_path)

    all_failed = bool(explanations) and all(item.error for item in explanations)
    return EXIT_ERROR if all_failed else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="explain.py",
        description="Explain each slide of a PowerPoint presentation using Google Gemini. "
                    f"Reads the API key from the {config.API_KEY_ENV_VAR} environment variable.",
    )
    parser.add_argument("pptx", help="path to the .pptx presentation")
    parser.add_argument(
        "-o", "--output-dir",
        help="folder for the JSON output (default: next to the presentation)",
    )
    parser.add_argument(
        "-m", "--model",
        default=os.environ.get(config.MODEL_ENV_VAR, config.DEFAULT_MODEL),
        help=f"Gemini model to use (default: ${config.MODEL_ENV_VAR} or {config.DEFAULT_MODEL})",
    )
    parser.add_argument(
        "-t", "--timeout", type=positive_float, default=config.DEFAULT_TIMEOUT_SECONDS,
        help="seconds to wait for each request (default: %(default)s)",
    )
    parser.add_argument(
        "-c", "--concurrency", type=positive_int, default=config.DEFAULT_CONCURRENCY,
        help="maximum requests in flight at once (default: %(default)s)",
    )
    parser.add_argument(
        "-r", "--max-retries", type=non_negative_int, default=config.DEFAULT_MAX_RETRIES,
        help="retries for throttled (429) or failed (5xx) requests (default: %(default)s)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug logging")
    return parser


def configure_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )
    if not verbose:  # the HTTP library and the SDK log every request at INFO level
        for noisy_logger in ("httpx", "google_genai"):
            logging.getLogger(noisy_logger).setLevel(logging.WARNING)


def log_summary(explanations: list[SlideExplanation], output_path: Path) -> None:
    failed = [item.slide_number for item in explanations if item.error]
    logger.info("Saved %d explanations to %s", len(explanations) - len(failed), output_path)
    if failed:
        logger.warning("Slides that failed (see 'error' in the JSON): %s",
                       ", ".join(map(str, failed)))


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def non_negative_int(value: str) -> int:
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return number


def positive_float(value: str) -> float:
    number = float(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return number
