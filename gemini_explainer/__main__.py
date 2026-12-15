"""Allows running the package with: python -m gemini_explainer lecture.pptx"""

import sys

from .cli import main

sys.exit(main())
