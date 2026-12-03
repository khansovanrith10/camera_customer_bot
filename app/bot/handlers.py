import logging
from typing import Optional

from telegram import Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from app.bot.callbacks import handle_callback_query, notify_admin_if_needed
from app.bot.keyboards import (
    build_categories_keyboard,
    build_language_keyboard,
    build_main_menu_keyboard,
    keyboard_for_reply,
)
from app.database.connection import get_session
from app.services.ai_service import AIService
from app.services.response_service import BotReply, ResponseService
from app.utils.language import normalize_language, t
from app.utils.message_formatter import split_telegram_message

logger = logging.getLogger(__name__)


async def _send_reply(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    reply: BotReply,
) -> None:
    """Send a BotReply safely, splitting long messages and notifying admin if needed."""
    await notify_admin_if_needed(context, reply)
    if update.effective_message is None:
        return

    chunks = split_telegram_message(reply.text)
    markup = keyboard_for_reply(reply)
    for idx, chunk in enumerate(chunks):
        is_last = idx == len(chunks) - 1
        await update.effective_message.reply_text(
            text=chunk,
            parse_mode=ParseMode.HTML,
            reply_markup=markup if is_last else None,
        )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None:
        return
    context.user_data.pop("focused_product_id", None)
    ai_service: AIService = context.application.bot_data["ai_service"]
    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        reply = await service.handle_start(
            user.id, user.username, user.first_name, user.last_name
        )
    await _send_reply(update, context, reply)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or update.effective_message is None:
        return
    ai_service: AIService = context.application.bot_data["ai_service"]
    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        customer = await service.register_customer(
            user.id, user.username, user.first_name, user.last_name
        )
        lang = normalize_language(customer.preferred_language)
    await update.effective_message.reply_text(
        text=t("help", lang),
        parse_mode=ParseMode.HTML,
        reply_markup=build_main_menu_keyboard(lang),
    )


async def catalog_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or update.effective_message is None:
        return
    ai_service: AIService = context.application.bot_data["ai_service"]
    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        customer = await service.register_customer(
            user.id, user.username, user.first_name, user.last_name
        )
        lang = normalize_language(customer.preferred_language)
    await update.effective_message.reply_text(
        text=t("choose_category", lang),
        parse_mode=ParseMode.HTML,
        reply_markup=build_categories_keyboard(lang),
    )


async def language_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None or update.effective_message is None:
        return
    ai_service: AIService = context.application.bot_data["ai_service"]
    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        customer = await service.register_customer(
            user.id, user.username, user.first_name, user.last_name
        )
        lang = normalize_language(customer.preferred_language)
    await update.effective_message.reply_text(
        text=t("choose_language", lang),
        parse_mode=ParseMode.HTML,
        reply_markup=build_language_keyboard(),
    )


async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None:
        return
    ai_service: AIService = context.application.bot_data["ai_service"]
    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        reply = await service.handle_contact(
            user.id, user.username, user.first_name, user.last_name
        )
    await _send_reply(update, context, reply)


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if user is None:
        return
    context.user_data.pop("focused_product_id", None)
    ai_service: AIService = context.application.bot_data["ai_service"]
    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        reply = await service.handle_reset(
            user.id, user.username, user.first_name, user.last_name
        )
    await _send_reply(update, context, reply)


async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Auto-reply to any incoming customer text message in English or Khmer."""
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None or not message.text:
        return

    await context.bot.send_chat_action(chat_id=message.chat_id, action=ChatAction.TYPING)

    focused_product_id: Optional[int] = context.user_data.pop("focused_product_id", None)
    ai_service: AIService = context.application.bot_data["ai_service"]

    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        reply = await service.handle_text_message(
            telegram_user_id=user.id,
            chat_id=message.chat_id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            text=message.text,
            focused_product_id=focused_product_id,
        )

    await _send_reply(update, context, reply)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log unhandled exceptions and notify the user politely."""
    logger.exception("Unhandled exception while processing update %s", update, exc_info=context.error)
    if isinstance(update, Update) and update.effective_message is not None:
        try:
            await update.effective_message.reply_text(
                text=t("error_generic", "en"),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            logger.exception("Failed to send error fallback message.")


def register_handlers(application: Application) -> None:
    """Attach all command, callback, message, and error handlers."""
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("catalog", catalog_command))
    application.add_handler(CommandHandler("language", language_command))
    application.add_handler(CommandHandler("contact", contact_command))
    application.add_handler(CommandHandler("reset", reset_command))
    application.add_handler(CallbackQueryHandler(handle_callback_query))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler))
    application.add_error_handler(error_handler)
