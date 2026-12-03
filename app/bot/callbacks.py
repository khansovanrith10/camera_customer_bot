from decimal import Decimal
import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from app.bot.keyboards import (
    build_budget_keyboard,
    build_categories_keyboard,
    build_language_keyboard,
    keyboard_for_reply,
)
from app.config.settings import get_settings
from app.database.connection import get_session
from app.services.ai_service import AIService
from app.services.response_service import BotReply, ResponseService
from app.utils.language import normalize_language, t
from app.utils.message_formatter import escape_html

logger = logging.getLogger(__name__)


async def notify_admin_if_needed(
    context: ContextTypes.DEFAULT_TYPE, reply: BotReply
) -> None:
    """Forward ticket/handoff alerts to the configured admin Telegram chat."""
    if not reply.notify_admin_text:
        return
    settings = get_settings()
    if not settings.admin_chat_id:
        return
    try:
        await context.bot.send_message(
            chat_id=settings.admin_chat_id,
            text=reply.notify_admin_text,
        )
    except Exception:
        logger.exception("Failed to send admin notification to chat %s", settings.admin_chat_id)


async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route all inline keyboard button callbacks."""
    query = update.callback_query
    user = update.effective_user
    if query is None or user is None:
        return

    await query.answer()
    data = query.data or ""
    action, _, payload = data.partition(":")

    ai_service: AIService = context.application.bot_data["ai_service"]

    async with get_session() as session:
        service = ResponseService(session=session, ai_service=ai_service)
        customer = await service.register_customer(
            telegram_user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
        )
        lang = normalize_language(customer.preferred_language)

        if action == "menu":
            if payload == "main":
                reply = await service.handle_start(
                    user.id, user.username, user.first_name, user.last_name
                )
                await query.edit_message_text(
                    text=reply.text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard_for_reply(reply),
                )
                return
            if payload == "categories":
                await query.edit_message_text(
                    text=t("choose_category", lang),
                    parse_mode=ParseMode.HTML,
                    reply_markup=build_categories_keyboard(lang),
                )
                return
            if payload == "budget":
                await query.edit_message_text(
                    text=t("choose_budget", lang),
                    parse_mode=ParseMode.HTML,
                    reply_markup=build_budget_keyboard(lang),
                )
                return
            if payload == "language":
                await query.edit_message_text(
                    text=t("choose_language", lang),
                    parse_mode=ParseMode.HTML,
                    reply_markup=build_language_keyboard(),
                )
                return
            if payload == "contact":
                reply = await service.handle_contact(
                    user.id, user.username, user.first_name, user.last_name
                )
                await query.edit_message_text(
                    text=reply.text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard_for_reply(reply),
                )
                return

        if action == "lang":
            reply = await service.handle_language_change(
                user.id, user.username, user.first_name, user.last_name, new_language=payload
            )
            await query.edit_message_text(
                text=reply.text,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard_for_reply(reply),
            )
            return

        if action == "cat":
            reply = await service.handle_category_browse(
                user.id, user.username, user.first_name, user.last_name, category=payload
            )
            markup = keyboard_for_reply(reply) or build_categories_keyboard(reply.language)
            await query.edit_message_text(
                text=reply.text,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
            return

        if action == "budget":
            parts = payload.split(":")
            if len(parts) == 2:
                min_p = Decimal(parts[0])
                max_p = Decimal(parts[1])
                label = f"${min_p:,.0f} - ${max_p:,.0f}" if max_p < 99999 else f"${min_p:,.0f}+"
                reply = await service.handle_budget_browse(
                    user.id,
                    user.username,
                    user.first_name,
                    user.last_name,
                    min_price=min_p,
                    max_price=max_p,
                    label=label,
                )
                markup = keyboard_for_reply(reply) or build_budget_keyboard(reply.language)
                await query.edit_message_text(
                    text=reply.text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=markup,
                )
                return

        if action == "prod" and payload.isdigit():
            reply = await service.handle_product_detail(
                user.id, user.username, user.first_name, user.last_name, product_id=int(payload)
            )
            await query.edit_message_text(
                text=reply.text,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard_for_reply(reply),
            )
            return

        if action == "ask" and payload.isdigit():
            product_id = int(payload)
            reply = await service.handle_product_detail(
                user.id, user.username, user.first_name, user.last_name, product_id=product_id
            )
            if reply.selected_product:
                context.user_data["focused_product_id"] = product_id
                prompt_text = t(
                    "ask_about_prompt",
                    reply.language,
                    product_name=escape_html(reply.selected_product.name),
                )
                await query.message.reply_text(text=prompt_text, parse_mode=ParseMode.HTML)
            return

        if action == "quote" and payload.isdigit():
            reply = await service.handle_inquiry_ticket(
                telegram_user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                inquiry_type="quote",
                product_id=int(payload),
                notes="Customer requested quote/reservation via inline button.",
            )
            await notify_admin_if_needed(context, reply)
            await query.message.reply_text(
                text=reply.text,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard_for_reply(reply),
            )
            return

        if action == "handoff":
            reply = await service.handle_inquiry_ticket(
                telegram_user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                inquiry_type="human_handoff",
                product_id=context.user_data.get("focused_product_id"),
                notes="Customer tapped Talk to Staff.",
            )
            await notify_admin_if_needed(context, reply)
            await query.message.reply_text(
                text=reply.text,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard_for_reply(reply),
            )
            return
