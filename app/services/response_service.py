from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.database.models import Customer, InquiryTicket, Product
from app.services.ai_service import AIService
from app.services.conversation_service import ConversationService
from app.services.customer_service import CustomerService
from app.services.product_service import ProductService
from app.utils.language import detect_language, get_category_label, normalize_language, t
from app.utils.message_formatter import (
    escape_html,
    format_product_card,
    format_product_list,
    format_ticket_confirmation,
)

_HUMAN_HANDOFF_KEYWORDS = (
    "talk to staff",
    "speak to staff",
    "contact staff",
    "talk to human",
    "speak with human",
    "human agent",
    "human support",
    "live agent",
    "salesperson",
    "sales staff",
    "real person",
    "customer service",
    "អ្នកលក់",
    "និយាយជាមួយមនុស្ស",
    "ជួបបុគ្គលិក",
    "និយាយជាមួយបុគ្គលិក",
    "ទាក់ទងបុគ្គលិក",
)

_HUMAN_HANDOFF_EXACT = frozenset({"staff", "human", "agent", "បុគ្គលិក"})

_CONTACT_KEYWORDS = (
    "address",
    "location",
    "where is your shop",
    "phone number",
    "opening hours",
    "open hours",
    "ទីតាំង",
    "អាសយដ្ឋាន",
    "លេខទូរស័ព្ទ",
    "ម៉ោងបើក",
    "ហាងនៅឯណា",
)


@dataclass
class BotReply:
    """Structured output produced by ResponseService for Telegram handlers."""

    text: str
    language: str
    keyboard_mode: str = "main_compact"
    products: Sequence[Product] = field(default_factory=list)
    selected_product: Optional[Product] = None
    ticket: Optional[InquiryTicket] = None
    notify_admin_text: Optional[str] = None


class ResponseService:
    """Orchestrates customer registration, intent handling, AI replies, and logging."""

    def __init__(self, session: AsyncSession, ai_service: AIService) -> None:
        self._settings = get_settings()
        self._customer_svc = CustomerService(session)
        self._product_svc = ProductService(session)
        self._conv_svc = ConversationService(session)
        self._ai_svc = ai_service

    async def register_customer(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
    ) -> Customer:
        return await self._customer_svc.get_or_register(
            telegram_user_id=telegram_user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )

    async def handle_start(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        return BotReply(
            text=t("welcome", lang, shop_name=escape_html(self._settings.shop_name)),
            language=lang,
            keyboard_mode="main",
        )

    async def handle_language_change(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        new_language: str,
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        await self._customer_svc.set_language(customer, new_language)
        lang = normalize_language(customer.preferred_language)
        return BotReply(
            text=t("language_updated", lang),
            language=lang,
            keyboard_mode="main",
        )

    async def handle_reset(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        await self._customer_svc.reset_ai_context(customer)
        lang = normalize_language(customer.preferred_language)
        return BotReply(
            text=t("context_reset", lang),
            language=lang,
            keyboard_mode="main",
        )

    async def handle_contact(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        return BotReply(
            text=t(
                "contact_info",
                lang,
                shop_name=escape_html(self._settings.shop_name),
                shop_phone=escape_html(self._settings.shop_phone),
                shop_location=escape_html(self._settings.shop_location),
                shop_hours=escape_html(self._settings.shop_hours),
            ),
            language=lang,
            keyboard_mode="contact",
        )

    async def handle_category_browse(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        category: str,
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        products = await self._product_svc.list_by_category(category=category, limit=None)
        label = get_category_label(category, lang)
        header = f"📂 <b>{escape_html(label)}</b>"
        return BotReply(
            text=format_product_list(products, lang=lang, header=header),
            language=lang,
            keyboard_mode="product_list",
            products=products,
        )

    async def handle_budget_browse(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        min_price: Optional[Decimal],
        max_price: Optional[Decimal],
        label: str,
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        products = await self._product_svc.list_by_budget(
            min_price=min_price, max_price=max_price, limit=10
        )
        header = f"💵 <b>{escape_html(label)}</b>"
        return BotReply(
            text=format_product_list(products, lang=lang, header=header),
            language=lang,
            keyboard_mode="product_list",
            products=products,
        )

    async def handle_product_detail(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        product_id: int,
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        product = await self._product_svc.get_product(product_id)
        if product is None:
            return BotReply(
                text=t("product_not_found", lang),
                language=lang,
                keyboard_mode="main",
            )
        return BotReply(
            text=format_product_card(product, lang=lang),
            language=lang,
            keyboard_mode="product_detail",
            selected_product=product,
        )

    async def handle_inquiry_ticket(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        inquiry_type: str,
        product_id: Optional[int] = None,
        notes: str = "",
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        product = await self._product_svc.get_product(product_id) if product_id else None
        ticket = await self._conv_svc.create_inquiry_ticket(
            customer=customer,
            inquiry_type=inquiry_type,
            product_id=product.id if product else None,
            notes=notes or (product.name if product else "General customer request"),
        )
        user_label = f"@{username}" if username else (first_name or str(telegram_user_id))
        product_label = f"{product.name} ({product.sku})" if product else "General Support"
        admin_text = (
            f"🔔 New Customer Ticket #{ticket.id}\n"
            f"Type: {inquiry_type}\n"
            f"Customer: {user_label} (ID: {telegram_user_id})\n"
            f"Product/Topic: {product_label}\n"
            f"Notes: {ticket.notes}"
        )
        return BotReply(
            text=format_ticket_confirmation(
                ticket=ticket,
                lang=lang,
                shop_name=self._settings.shop_name,
                shop_phone=self._settings.shop_phone,
                product=product,
            ),
            language=lang,
            keyboard_mode="main",
            selected_product=product,
            ticket=ticket,
            notify_admin_text=admin_text,
        )

    async def handle_order_request(
        self,
        telegram_user_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        product_id: int,
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = normalize_language(customer.preferred_language)
        product = await self._product_svc.get_product(product_id)
        if product is None:
            return BotReply(
                text=t("product_not_found", lang),
                language=lang,
                keyboard_mode="main",
            )

        ticket, created = await self._conv_svc.create_order_request(
            customer=customer,
            product_id=product.id,
        )
        customer_label = f"@{username}" if username else (first_name or str(telegram_user_id))
        admin_text = None
        if created:
            admin_text = (
                f"🔔 New Order Request #{ticket.id}\n"
                f"Customer: {customer_label} (ID: {telegram_user_id})\n"
                f"Product: {product.name} ({product.sku})\n"
                "Status: awaiting staff confirmation; no payment was collected."
            )

        confirmation_key = (
            "order_request_created" if created else "order_request_exists"
        )
        return BotReply(
            text=t(
                confirmation_key,
                lang,
                ticket_id=ticket.id,
                product_name=escape_html(product.name),
            ),
            language=lang,
            keyboard_mode="main",
            selected_product=product,
            ticket=ticket,
            notify_admin_text=admin_text,
        )

    async def handle_text_message(
        self,
        telegram_user_id: int,
        chat_id: int,
        username: Optional[str],
        first_name: Optional[str],
        last_name: Optional[str],
        text: str,
        focused_product_id: Optional[int] = None,
    ) -> BotReply:
        customer = await self.register_customer(
            telegram_user_id, username, first_name, last_name
        )
        lang = detect_language(text, fallback=customer.preferred_language)
        if lang != customer.preferred_language:
            await self._customer_svc.set_language(customer, lang)

        lowered = text.lower().strip()
        if lowered in _HUMAN_HANDOFF_EXACT or any(
            kw in lowered for kw in _HUMAN_HANDOFF_KEYWORDS
        ):
            await self._conv_svc.log_user_message(
                customer, chat_id, text, lang, intent="human_handoff"
            )
            reply = await self.handle_inquiry_ticket(
                telegram_user_id=telegram_user_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                inquiry_type="human_handoff",
                product_id=focused_product_id,
                notes=text,
            )
            await self._conv_svc.log_assistant_message(
                customer, chat_id, reply.text, lang, intent="human_handoff"
            )
            return reply

        if any(kw in lowered for kw in _CONTACT_KEYWORDS):
            await self._conv_svc.log_user_message(
                customer, chat_id, text, lang, intent="contact_info"
            )
            reply = await self.handle_contact(
                telegram_user_id, username, first_name, last_name
            )
            await self._conv_svc.log_assistant_message(
                customer, chat_id, reply.text, lang, intent="contact_info"
            )
            return reply

        await self._conv_svc.log_user_message(
            customer, chat_id, text, lang, intent="product_qa"
        )

        # Gather relevant inventory for strict grounding
        relevant_products = list(await self._product_svc.find_relevant_products(text, limit=8))
        if focused_product_id:
            focused = await self._product_svc.get_product(focused_product_id)
            if focused and all(p.id != focused.id for p in relevant_products):
                relevant_products.insert(0, focused)

        catalog_context = self._product_svc.build_catalog_context(relevant_products)
        history = await self._conv_svc.get_recent_history(customer, limit=8)

        ai_reply = await self._ai_svc.generate_reply(
            user_message=text,
            language=lang,
            catalog_context=catalog_context,
            history=history,
            previous_interaction_id=customer.last_interaction_id,
        )

        if ai_reply is not None:
            if ai_reply.interaction_id:
                await self._customer_svc.save_interaction_id(customer, ai_reply.interaction_id)
            safe_html = escape_html(ai_reply.text)
            await self._conv_svc.log_assistant_message(
                customer=customer,
                chat_id=chat_id,
                text=ai_reply.text,
                language=lang,
                intent="product_qa",
                gemini_interaction_id=ai_reply.interaction_id,
            )
            return BotReply(
                text=safe_html,
                language=lang,
                keyboard_mode="product_list" if relevant_products else "main_compact",
                products=relevant_products[:5],
            )

        # Fallback if Gemini API key is missing or unreachable
        fallback_list = format_product_list(
            relevant_products[:5],
            lang=lang,
            header=t("ai_fallback", lang),
        )
        await self._conv_svc.log_assistant_message(
            customer, chat_id, fallback_list, lang, intent="catalog_fallback"
        )
        return BotReply(
            text=fallback_list,
            language=lang,
            keyboard_mode="product_list" if relevant_products else "contact",
            products=relevant_products[:5],
        )
