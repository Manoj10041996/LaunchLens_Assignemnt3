import os

REQUIRED_ENV_VARS = ["ANTHROPIC_API_KEY", "SERPAPI_API_KEY", "OXYLABS_USERNAME", "OXYLABS_PASSWORD"]


def validate_env() -> None:
    missing = [v for v in REQUIRED_ENV_VARS if not os.getenv(v)]
    if missing:
        raise SystemExit(
            f"Missing required environment variable(s): {', '.join(missing)}.\n"
            f"Copy .env.example to .env and fill in real values before running."
        )
