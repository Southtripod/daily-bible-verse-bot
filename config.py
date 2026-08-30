"""Configuration module for the Daily Bible Verse Bot."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


class Config:
    """Bot Configuration."""

    BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    DATABASE_PATH: str = str(
        BASE_DIR / os.getenv("DATABASE_PATH", "data/bible_bot.db")
    )
    DEFAULT_DELIVERY_TIME: str = os.getenv("DEFAULT_DELIVERY_TIME", "08:00")
    DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "UTC")
    DEFAULT_TRANSLATION: str = os.getenv("DEFAULT_TRANSLATION", "web").lower()

    # Comma-separated admin IDs
    ADMIN_IDS_RAW: str = os.getenv("ADMIN_USER_IDS", "")
    ADMIN_IDS: list[int] = [
        int(uid.strip())
        for uid in ADMIN_IDS_RAW.split(",")
        if uid.strip().isdigit()
    ]

    # Available Bible Translations on bible-api.com
    SUPPORTED_TRANSLATIONS: dict[str, str] = {
        "web": "World English Bible (Default, Modern English)",
        "kjv": "King James Version (Traditional)",
        "bbe": "Bible in Basic English",
        "oeb-cw": "Open English Bible (Commonwealth)",
        "oeb-us": "Open English Bible (US)",
        "almeida": "João Ferreira de Almeida (Portuguese)",
        "rvr": "Reina-Valera 1909 (Spanish)",
        "cherokee": "Cherokee New Testament",
    }

    # Available Topics
    SUPPORTED_TOPICS: list[str] = [
        "Faith",
        "Hope",
        "Love",
        "Peace",
        "Strength",
        "Comfort",
        "Wisdom",
        "Joy",
        "Gratitude",
        "Anxiety & Worry",
        "Forgiveness",
        "Guidance",
        "Protection",
        "Praise",
    ]

    @classmethod
    def is_token_configured(cls) -> bool:
        """Check if bot token has been configured with a non-placeholder value."""
        return bool(
            cls.BOT_TOKEN
            and cls.BOT_TOKEN != "your_bot_token_here"
            and len(cls.BOT_TOKEN) > 15
        )

    @classmethod
    def is_admin(cls, user_id: int) -> bool:
        """Check if user is an administrator."""
        return user_id in cls.ADMIN_IDS
