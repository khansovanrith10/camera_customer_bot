from decimal import Decimal, InvalidOperation
import logging
from pathlib import Path

from telegram import CallbackQuery, InlineKeyboardMarkup, Message, Update
from telegram.constants import ChatType, ParseMode
from telegram.error import BadRequest, Forbidden, TelegramError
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
PRODUCT_IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "product_images"
NETWORK_CABLE_IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "network_cable"
MICRO_MEMORY_IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "micro_memories"
NETWORKING_IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "networking"
TELEGRAM_MAX_PHOTO_BYTES = 10 * 1024 * 1024


def _product_image_path(category: str, filename: str) -> Path:
    if category == "network_cable":
        image_dir=NETWORK_CABLE_IMAGES_DIR
    elif category == "micro_memmory":
        image_dir=MICRO_MEMORY_IMAGES_DIR
    elif category == "networking":
        image_dir = NETWORKING_IMAGES_DIR
    else :
        image_dir = PRODUCT_IMAGES_DIR
    return image_dir / filename


async def _clear_reply_markup(query: CallbackQuery) -> None:
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            logger.debug("Could not clear reply markup: %s", exc)


async def _edit_or_reply_callback_text(
    query: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None,
) -> None:
    message = query.message
    if isinstance(message, Message) and message.text is None:
        await _clear_reply_markup(query)
        await message.reply_text(
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
        )
        return

    try:
        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
        )
    except BadRequest as exc:
        if "message is not modified" in str(exc).lower():
            return
        if "there is no text in the message to edit" in str(exc).lower() and isinstance(
            message, Message
        ):
            await _clear_reply_markup(query)
            await message.reply_text(
                text=text,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
            return
        raise


async def notify_admin_if_needed(
    context: ContextTypes.DEFAULT_TYPE, reply: BotReply
) -> None:
    """Forward ticket/handoff alerts to the configured admin Telegram chat."""
    if not reply.notify_admin_text:
        return
    settings = get_settings()
    if not settings.admin_chat_id:
        return

    product = reply.selected_product
    if product and product.image_filename:
        if Path(product.image_filename).name != product.image_filename:
            logger.error("Invalid product image filename for product %s", product.id)
        else:
            image_path = _product_image_path(product.category, product.image_filename)
            try:
                image_size = image_path.stat().st_size
                if image_size <= TELEGRAM_MAX_PHOTO_BYTES and len(reply.notify_admin_text) <= 1024:
                    with image_path.open("rb") as image:
                        await context.bot.send_photo(
                            chat_id=settings.admin_chat_id,
                            photo=image,
                            caption=reply.notify_admin_text,
                        )
                    return
                if image_size > TELEGRAM_MAX_PHOTO_BYTES:
                    logger.warning(
                        "Skipping oversized admin alert image for product %s",
                        product.id,
                    )
            except (OSError, TelegramError):
                logger.exception(
                    "Could not send admin alert image for product %s", product.id
                )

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
                await _edit_or_reply_callback_text(
                    query=query,
                    text=reply.text,
                    reply_markup=keyboard_for_reply(reply),
                )
                return
            if payload == "categories":
                await _edit_or_reply_callback_text(
                    query=query,
                    text=t("choose_category", lang),
                    reply_markup=build_categories_keyboard(lang),
                )
                return
            if payload == "budget":
                await _edit_or_reply_callback_text(
                    query=query,
                    text=t("choose_budget", lang),
                    reply_markup=build_budget_keyboard(lang),
                )
                return
            if payload == "language":
                await _edit_or_reply_callback_text(
                    query=query,
                    text=t("choose_language", lang),
                    reply_markup=build_language_keyboard(),
                )
                return
            if payload == "contact":
                reply = await service.handle_contact(
                    user.id, user.username, user.first_name, user.last_name
                )
                await _edit_or_reply_callback_text(
                    query=query,
                    text=reply.text,
                    reply_markup=keyboard_for_reply(reply),
                )
                return

        if action == "lang":
            reply = await service.handle_language_change(
                user.id, user.username, user.first_name, user.last_name, new_language=payload
            )
            await _edit_or_reply_callback_text(
                query=query,
                text=reply.text,
                reply_markup=keyboard_for_reply(reply),
            )
            return

        if action == "cat":
            reply = await service.handle_category_browse(
                user.id, user.username, user.first_name, user.last_name, category=payload
            )
            markup = keyboard_for_reply(reply) or build_categories_keyboard(reply.language)
            await _edit_or_reply_callback_text(
                query=query,
                text=reply.text,
                reply_markup=markup,
            )
            return

        if action == "budget":
            parts = payload.split(":")
            if len(parts) == 2:
                try:
                    min_p = Decimal(parts[0])
                    max_p = Decimal(parts[1])
                except InvalidOperation:
                    logger.warning("Invalid budget callback payload: %s", payload)
                    return
                label = f"${min_p:,.0f} - ${max_p:,.0f}" if max_p < 99999 else f"${min_p:,.0f}+"
                reply = await service.handle_budget_browse(
                    user.id,
                    user.username,
                    user.first_name,
                    user.last_name,
                    min_price=min_p,
                    max_price=None if max_p >= 99999 else max_p,
                    label=label,
                )
                markup = keyboard_for_reply(reply) or build_budget_keyboard(reply.language)
                await _edit_or_reply_callback_text(
                    query=query,
                    text=reply.text,
                    reply_markup=markup,
                )
                return

        if action == "prod" and payload.isdigit():
            reply = await service.handle_product_detail(
                user.id, user.username, user.first_name, user.last_name, product_id=int(payload)
            )
            product = reply.selected_product
            if product and product.image_filename and isinstance(query.message, Message):
                if Path(product.image_filename).name != product.image_filename:
                    logger.error(
                        "Invalid product image filename for product %s: %s",
                        product.id,
                        product.image_filename,
                    )
                else:
                    image_path = _product_image_path(
                        product.category, product.image_filename
                    )
                    markup = keyboard_for_reply(reply)
                    try:
                        image_size = image_path.stat().st_size
                    except OSError:
                        logger.exception(
                            "Could not read image metadata for product %s", product.id
                        )
                        image_size = None

                    if image_size is not None and image_size <= TELEGRAM_MAX_PHOTO_BYTES:
                        try:
                            with image_path.open("rb") as image:
                                if len(reply.text) <= 1024:
                                    await query.message.reply_photo(
                                        photo=image,
                                        caption=reply.text,
                                        parse_mode=ParseMode.HTML,
                                        reply_markup=markup,
                                    )
                                else:
                                    await query.message.reply_photo(photo=image)
                                    await query.message.reply_text(
                                        text=reply.text,
                                        parse_mode=ParseMode.HTML,
                                        reply_markup=markup,
                                    )
                        except (OSError, TelegramError):
                            logger.exception("Could not send image for product %s", product.id)
                        else:
                            await _clear_reply_markup(query)
                            return
                    else:
                        logger.warning(
                            "Skipping unavailable or oversized image for product %s",
                            product.id,
                        )

            await _edit_or_reply_callback_text(
                query=query,
                text=reply.text,
                reply_markup=keyboard_for_reply(reply),
            )
            return

        if action == "ask" and payload.isdigit():
            product_id = int(payload)
            reply = await service.handle_product_detail(
                user.id, user.username, user.first_name, user.last_name, product_id=product_id
            )
            if reply.selected_product and isinstance(query.message, Message):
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
            if isinstance(query.message, Message):
                await query.message.reply_text(
                    text=reply.text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard_for_reply(reply),
                )
            return

        if action == "order" and payload.isdigit():
            reply = await service.handle_order_request(
                telegram_user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                product_id=int(payload),
            )
            await notify_admin_if_needed(context, reply)
            reply_markup = keyboard_for_reply(reply)
            if query.message is not None and query.message.chat.type == ChatType.PRIVATE:
                await query.message.reply_text(
                    text=reply.text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=reply_markup,
                )
            else:
                try:
                    await context.bot.send_message(
                        chat_id=user.id,
                        text=reply.text,
                        parse_mode=ParseMode.HTML,
                        reply_markup=reply_markup,
                    )
                except Forbidden:
                    logger.warning(
                        "Could not privately deliver an order confirmation; "
                        "the user must start the bot in a private chat first."
                    )
                    if query.message is not None:
                        await query.message.reply_text(
                            text=t("order_request_private_chat", lang),
                            parse_mode=ParseMode.HTML,
                        )
            if query.message is not None:
                await _clear_reply_markup(query)
            return

        if action == "handoff":
            focused_product_id = context.user_data.pop("focused_product_id", None)
            reply = await service.handle_inquiry_ticket(
                telegram_user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                inquiry_type="human_handoff",
                product_id=focused_product_id,
                notes="Customer tapped Talk to Staff.",
            )
            await notify_admin_if_needed(context, reply)
            if isinstance(query.message, Message):
                await query.message.reply_text(
                    text=reply.text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard_for_reply(reply),
                )
            return
