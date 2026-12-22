import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent


def load_config():
    env_file = BASE_DIR / ".env"
    if env_file.is_file():
        load_dotenv(env_file)

    return {
        "APP_ENV": os.getenv("APP_ENV") or "development",
        "DATABASE_PATH": os.getenv("DATABASE_PATH") or "instance/erazzle.sqlite3",
        "SECRET_KEY": os.getenv("SECRET_KEY") or "replace-with-a-locally-generated-secret",
        "MAX_ROUNDS": int(os.getenv("MAX_ROUNDS") or "20"),
    }
