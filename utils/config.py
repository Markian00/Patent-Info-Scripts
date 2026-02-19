"""
Central configuration — loads API keys from the .env file.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (one level above utils/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)


def get_api_key(name: str) -> str | None:
    """Return the value of an API-key environment variable, or None."""
    value = os.getenv(name)
    if value and value.startswith("your_"):
        return None  # placeholder hasn't been replaced yet
    return value
