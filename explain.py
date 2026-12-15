"""Entry script: explain a PowerPoint presentation with Gemini.

Usage:
    python explain.py path/to/lecture.pptx [--output-dir DIR] [--model NAME] ...

Run `python explain.py --help` for all options.
"""

import sys

from gemini_explainer.cli import main

if __name__ == "__main__":
    sys.exit(main())
