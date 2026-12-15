"""Central configuration values and their defaults.

Everything tunable lives here so the rest of the code never hard-codes a magic number.
"""

API_KEY_ENV_VAR = "GEMINI_API_KEY"
MODEL_ENV_VAR = "GEMINI_MODEL"

# "gemini-pro" (used in the assignment text) has been retired by Google.
# "gemini-flash-latest" is an alias that always points at the newest Flash model,
# which is available on the free tier. Override with --model or GEMINI_MODEL.
DEFAULT_MODEL = "gemini-flash-latest"

# Seconds to wait for a single Gemini request before giving up on it.
DEFAULT_TIMEOUT_SECONDS = 60.0

# How many requests may be in flight at the same time. The free tier allows only a
# handful of requests per minute, so we stay conservative by default.
DEFAULT_CONCURRENCY = 3

# How many times a throttled (429) or temporarily failing (5xx) request is retried.
DEFAULT_MAX_RETRIES = 4

# Exponential back-off between retries: BASE * 2**attempt seconds, capped at MAX.
BACKOFF_BASE_SECONDS = 2.0
BACKOFF_MAX_SECONDS = 60.0

# HTTP status codes worth retrying: throttling and transient server errors.
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})

OUTPUT_EXTENSION = ".json"
