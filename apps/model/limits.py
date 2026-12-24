"""Hard token and image limits for Patram 1.5 serving (32,768 total, 4,096 output reserve)."""

TOTAL_TOKEN_CAP = 32768
INPUT_TOKEN_CAP = 28672
OUTPUT_TOKEN_RESERVE = 4096
MAX_CONCURRENCY = 1
TIMEOUT_SECONDS = 180


def enforce_limits(input_tokens: int, requested_output_tokens: int) -> int:
    if input_tokens > INPUT_TOKEN_CAP:
        raise ValueError(f"input_tokens={input_tokens} exceeds {INPUT_TOKEN_CAP}")
    budget = min(requested_output_tokens, OUTPUT_TOKEN_RESERVE)
    if input_tokens + budget > TOTAL_TOKEN_CAP:
        raise ValueError(f"combined tokens {input_tokens + budget} exceed {TOTAL_TOKEN_CAP}")
    return budget
