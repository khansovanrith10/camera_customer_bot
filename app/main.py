import logging
from pathlib import Path
import re
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from telegram.ext import Application

from app.bot.handlers import register_handlers
from app.config.settings import get_settings
from app.database.connection import close_db, init_db
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)


class _TelegramTokenRedactionFilter(logging.Filter):
    _token_url = re.compile(r"(https?://api\.telegram\.org/bot)[^/\s\"']+")

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted_message = self._token_url.sub(r"\1[REDACTED]", message)
        if redacted_message != message:
            record.msg = redacted_message
            record.args = ()

        if record.exc_info:
            exception_text = logging.Formatter().formatException(record.exc_info)
            redacted_exception = self._token_url.sub(r"\1[REDACTED]", exception_text)
            if redacted_exception != exception_text:
                record.exc_text = redacted_exception
                record.exc_info = None
        return True


def _configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    for handler in logging.getLogger().handlers:
        handler.addFilter(_TelegramTokenRedactionFilter())


async def _post_init(application: Application) -> None:
    """Initialize PostgreSQL tables and shared services on startup."""
    await init_db()
    application.bot_data["ai_service"] = AIService()
    logger.info("Database initialized and AIService ready.")


async def _post_shutdown(application: Application) -> None:
    """Dispose PostgreSQL connection pool cleanly on shutdown."""
    await close_db()
    logger.info("Database connections closed.")


def main() -> None:
    settings = get_settings()
    _configure_logging(settings.log_level)

    token = settings.telegram_bot_token.strip()
    if not token or token == "your_telegram_bot_token_here":
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is missing or still a placeholder in .env."
        )

    application = (
        Application.builder()
        .token(token)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )
    register_handlers(application)

    logger.info("Starting %s Telegram auto-reply bot...", settings.shop_name)
    application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
