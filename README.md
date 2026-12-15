# Gemini-Explainer

Explains PowerPoint lectures slide by slide with Google's **Gemini** model.
Give it a `.pptx` file and it writes a `.json` file with a beginner-friendly explanation of every slide.

## Setup

Requires **Python 3.10+**.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

Get a free API key from [Google AI Studio](https://aistudio.google.com/apikey) and put it in an environment variable. Never put the key in the code.

```bash
# macOS / Linux
export GEMINI_API_KEY="your-api-key"
# Windows PowerShell
$env:GEMINI_API_KEY="your-api-key"
```

## Usage

```bash
python explain.py lecture.pptx                 # writes lecture.json next to the deck
python explain.py lecture.pptx -o results/     # writes results/lecture.json
python explain.py --help                       # all options
```

| Option | Default | Meaning |
|---|---|---|
| `-o, --output-dir` | next to the deck | Folder for the JSON file |
| `-m, --model` | `$GEMINI_MODEL` or `gemini-flash-latest` | Gemini model name |
| `-t, --timeout` | `60` | Seconds to wait for each request |
| `-c, --concurrency` | `3` | Requests sent at the same time |
| `-r, --max-retries` | `4` | Retries for throttled (429) or failed (5xx) requests |
| `-v, --verbose` | off | Debug logging |

The exit code is `0` on success, or `1` for a missing file, a missing API key, or when every slide failed.

### Output

A JSON list with one entry per slide that has text. Slides with no text are skipped.

```json
[
  {
    "slide_number": 2,
    "title": "What is Recursion?",
    "explanation": "This slide introduces recursion, which is ...",
    "error": null
  }
]
```

If one slide fails (a timeout, for example), its `explanation` is `null` and `error` says why. The other slides still run.

## How it works

```
explain.py                   entry script
gemini_explainer/
├── cli.py                   argparse CLI; wires the steps together
├── pptx_parser.py           python-pptx → SlideContent (title + body), skips empty slides
├── text_utils.py            sanitize_text(): whitespace, soft line breaks, invisible chars
├── prompts.py               builds the "explain this to a beginner" prompt
├── gemini_client.py         async Gemini calls: timeout, 429/5xx retry with back-off
├── explainer.py             runs all slides concurrently (asyncio.gather + Semaphore)
├── output.py                output path (<name>.json) and JSON writing
└── config.py                every default in one place
```

1. **Parse.** Every shape on every slide is read, including text inside **tables** and **grouped shapes**. The slide title is kept separate from the body.
2. **Sanitize.** Text is NFKC-normalized. Non-breaking spaces, tabs and repeated spaces collapse to single spaces. PowerPoint's soft line breaks (`\v`) become newlines. Zero-width characters and empty lines are removed.
3. **Prompt.** Each slide becomes a prompt asking Gemini to teach it to a beginner developer, with a short example.
4. **Ask concurrently.** All slides are sent with `asyncio.gather`, through the SDK's native async client (`client.aio`). An `asyncio.Semaphore` caps how many requests run at once, so the free tier's rate limit isn't flooded.
5. **Handle failures.**
   - Each request has a timeout (`asyncio.wait_for`).
   - On a **429** or a **5xx** error the request is retried. The wait is the `retryDelay` Gemini sends back, or exponential back-off with jitter when there isn't one.
   - Errors are caught and logged per slide and saved in the JSON, so one bad slide never crashes the run.
6. **Save.** Results are written in slide order to `<presentation name>.json`.

### A note on the SDK and model

The assignment mentions the `google-generativeai` package and the `gemini-pro` model. Both are now out of date:

- Google has **deprecated** `google-generativeai` and lists it as no longer maintained. Its replacement is the official **Google Gen AI SDK** (`google-genai`).
- `gemini-pro` has been **retired**.

This project therefore uses `google-genai`, which has real async support (`client.aio.models.generate_content`) instead of wrapping blocking calls in threads. The default model is `gemini-flash-latest`, an alias for the newest Flash model, which is on the free tier. To pick a specific model, use `--model` or `GEMINI_MODEL`.

### Free-tier limits

The free tier allows only a few requests per minute, and limits apply **per project**, not per API key. That is why the default concurrency is low (3) and throttled requests are retried instead of failing straight away.

For a long deck, lower `--concurrency` if you still see many 429 warnings. Requests per day reset at midnight Pacific time.

## Tests

```bash
pytest
```

- `tests/test_system.py` runs the script end to end on `tests/data/demo.pptx` and checks that the JSON file is created. These tests use a fake Gemini, so they run offline with no API key. They check that:
  - the empty slide is skipped
  - `--output-dir` works
  - a failing slide doesn't crash the run
  - the exit codes are correct
- `test_real_gemini_end_to_end` runs `explain.py` as a real process against the live API, using relative paths. It is skipped unless `GEMINI_API_KEY` is set.
- `tests/test_parsing.py` and `tests/test_gemini_client.py` are unit tests for:
  - sanitizing and table/group extraction
  - prompts and output paths
  - 429 retry, back-off, timeouts and empty replies

To rebuild the demo deck, run `python scripts/create_demo_pptx.py`. It deliberately contains:
- messy whitespace
- a soft line break
- an empty slide
- a code box
- a table
- a grouped shape
