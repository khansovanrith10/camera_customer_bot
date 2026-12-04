from decimal import Decimal
import json
import re
from typing import Any, Optional, Sequence

from sqlalchemy import String, and_, cast, desc, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import ConversationMessage, Customer, InquiryTicket, Product

_SEARCH_STOPWORDS = frozenset(
    {
        "do",
        "you",
        "have",
        "any",
        "is",
        "are",
        "the",
        "an",
        "for",
        "me",
        "my",
        "in",
        "on",
        "to",
        "of",
        "and",
        "or",
        "with",
        "what",
        "which",
        "can",
        "want",
        "need",
        "looking",
        "please",
        "hi",
        "hello",
        "hey",
        "price",
        "cost",
        "how",
        "much",
        "about",
        "tell",
        "recommend",
        "best",
        "good",
        "shop",
        "sell",
        "under",
        "over",
        "below",
        "above",
        "there",
        "some",
        "this",
        "that",
        "does",
        "support",
    }
)

_KHMER_SEARCH_KEYWORDS = (
    "កាមេរ៉ា",
    "វ៉ាយហ្វាយ",
    "ខាងក្រៅ",
    "ក្នុងផ្ទះ",
    "រ៉ោតទ័រ",
    "ស្វីច",
    "មេម៉ូរី",
    "ពណ៌",
    "យប់",
    "សុវត្ថិភាព",
    "ឯកជនភាព",
    "ស៊ីរ៉ែន",
    "សារ៉ែន",
    "វិល",
    "កែវ",
    "ឡេន",
    "បណ្តាញ",
    "បណ្ដាញ",
)

_KHMER_TOKEN_RE = re.compile(r"[\u1780-\u17FF]+")
_LATIN_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def _extract_search_tokens(query: str) -> list[str]:
    lowered = query.lower()
    tokens: list[str] = []
    seen: set[str] = set()

    def _add(tok: str) -> None:
        if tok and tok not in seen:
            seen.add(tok)
            tokens.append(tok)

    for tok in _LATIN_TOKEN_RE.findall(lowered):
        if len(tok) >= 2 and tok not in _SEARCH_STOPWORDS:
            _add(tok)

    for kw in _KHMER_SEARCH_KEYWORDS:
        if kw in query:
            _add(kw)

    for tok in _KHMER_TOKEN_RE.findall(query):
        if 2 <= len(tok) <= 12:
            _add(tok)

    return tokens[:10]


class CustomerRepository:
    """Data-access operations for Customer entities."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_telegram_id(self, telegram_user_id: int) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.telegram_user_id == telegram_user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert(
        self,
        telegram_user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        default_language: str = "en",
    ) -> Customer:
        customer = await self.get_by_telegram_id(telegram_user_id)
        if customer is None:
            customer = Customer(
                telegram_user_id=telegram_user_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                preferred_language=default_language,
            )
            self.session.add(customer)
            await self.session.flush()
            return customer

        customer.username = username
        customer.first_name = first_name
        customer.last_name = last_name
        await self.session.flush()
        return customer

    async def update_language(self, customer: Customer, language: str) -> Customer:
        customer.preferred_language = language
        await self.session.flush()
        return customer

    async def update_interaction_id(
        self, customer: Customer, interaction_id: Optional[str]
    ) -> Customer:
        customer.last_interaction_id = interaction_id
        await self.session.flush()
        return customer


class ProductRepository:
    """Data-access operations for camera inventory."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, product_id: int) -> Optional[Product]:
        stmt = select(Product).where(Product.id == product_id, Product.is_active.is_(True))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_sku(self, sku: str) -> Optional[Product]:
        stmt = select(Product).where(Product.sku == sku)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_active(
        self,
        category: Optional[str] = None,
        min_price: Optional[Decimal] = None,
        max_price: Optional[Decimal] = None,
        in_stock_only: bool = False,
        exclude_unpriced: bool = False,
        limit: Optional[int] = 20,
    ) -> Sequence[Product]:
        stmt = select(Product).where(Product.is_active.is_(True))
        if category:
            stmt = stmt.where(Product.category == category)
        if exclude_unpriced:
            stmt = stmt.where(Product.price_usd > 0)
        if min_price is not None:
            stmt = stmt.where(Product.price_usd >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price_usd <= max_price)
        if in_stock_only:
            stmt = stmt.where(Product.stock_qty > 0)
        stmt = stmt.order_by(Product.stock_qty.desc(), Product.price_usd.asc())
        if limit is not None:
            stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def search(self, query: str, limit: int = 10) -> Sequence[Product]:
        """Search products across name, brand, category, SKU, specs, and descriptions."""
        tokens = _extract_search_tokens(query)
        if not tokens:
            return []

        token_filters = []
        for tok in tokens:
            pattern = f"%{tok}%"
            token_filters.append(
                or_(
                    Product.name.ilike(pattern),
                    Product.name_km.ilike(pattern),
                    Product.brand.ilike(pattern),
                    Product.category.ilike(pattern),
                    Product.sku.ilike(pattern),
                    Product.description_en.ilike(pattern),
                    Product.description_km.ilike(pattern),
                    cast(Product.specs, String).ilike(pattern),
                )
            )

        stmt = (
            select(Product)
            .where(Product.is_active.is_(True), or_(*token_filters))
            .order_by(Product.stock_qty.desc(), Product.price_usd.asc())
        )
        result = await self.session.execute(stmt)
        candidates = list(result.scalars().all())
        if len(candidates) <= 1 or len(tokens) == 1:
            return candidates[:limit]

        def _relevance_score(product: Product) -> tuple[int, int, Decimal]:
            haystack = " ".join(
                [
                    product.name or "",
                    product.name_km or "",
                    product.brand or "",
                    product.category or "",
                    product.sku or "",
                    product.description_en or "",
                    product.description_km or "",
                    json.dumps(product.specs, ensure_ascii=False) if product.specs else "",
                ]
            ).lower()
            hits = sum(1 for tok in tokens if tok in haystack)
            return (hits, 1 if product.stock_qty > 0 else 0, -product.price_usd)

        candidates.sort(key=_relevance_score, reverse=True)
        return candidates[:limit]

    async def list_categories(self) -> list[tuple[str, int]]:
        stmt = (
            select(Product.category, func.count(Product.id))
            .where(Product.is_active.is_(True))
            .group_by(Product.category)
            .order_by(Product.category.asc())
        )
        result = await self.session.execute(stmt)
        return [(row[0], int(row[1])) for row in result.all()]

    async def upsert_by_sku(self, payload: dict[str, Any]) -> Product:
        existing = await self.get_by_sku(payload["sku"])
        if existing is None:
            product = Product(**payload)
            self.session.add(product)
            await self.session.flush()
            return product

        for key, value in payload.items():
            if key != "sku":
                setattr(existing, key, value)
        await self.session.flush()
        return existing


class ConversationRepository:
    """Data-access operations for customer conversation history."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_message(
        self,
        customer_id: int,
        telegram_chat_id: int,
        role: str,
        message_text: str,
        language: str = "en",
        intent: Optional[str] = None,
        gemini_interaction_id: Optional[str] = None,
    ) -> ConversationMessage:
        entry = ConversationMessage(
            customer_id=customer_id,
            telegram_chat_id=telegram_chat_id,
            role=role,
            language=language,
            intent=intent,
            message_text=message_text,
            gemini_interaction_id=gemini_interaction_id,
        )
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def get_recent_messages(
        self, customer_id: int, limit: int = 10
    ) -> list[ConversationMessage]:
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.customer_id == customer_id)
            .order_by(desc(ConversationMessage.id))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        rows = list(result.scalars().all())
        rows.reverse()
        return rows


class InquiryRepository:
    """Data-access operations for customer order, quote, and support tickets."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_order_request(
        self, customer_id: int, product_id: int
    ) -> tuple[InquiryTicket, bool]:
        order_request_filter = and_(
            InquiryTicket.inquiry_type == "order_request",
            InquiryTicket.status == "open",
        )
        stmt = (
            pg_insert(InquiryTicket)
            .values(
                customer_id=customer_id,
                product_id=product_id,
                inquiry_type="order_request",
                status="open",
                notes="Customer requested an order; awaiting staff confirmation.",
            )
            .on_conflict_do_nothing(
                index_elements=[InquiryTicket.customer_id, InquiryTicket.product_id],
                index_where=order_request_filter,
            )
            .returning(InquiryTicket.id)
        )
        result = await self.session.execute(stmt)
        ticket_id = result.scalar_one_or_none()
        created = ticket_id is not None

        if created:
            ticket_stmt = select(InquiryTicket).where(InquiryTicket.id == ticket_id)
        else:
            ticket_stmt = select(InquiryTicket).where(
                InquiryTicket.customer_id == customer_id,
                InquiryTicket.product_id == product_id,
                order_request_filter,
            )
        ticket_result = await self.session.execute(ticket_stmt)
        return ticket_result.scalar_one(), created

    async def create_ticket(
        self,
        customer_id: int,
        inquiry_type: str = "quote",
        product_id: Optional[int] = None,
        notes: str = "",
    ) -> InquiryTicket:
        ticket = InquiryTicket(
            customer_id=customer_id,
            product_id=product_id,
            inquiry_type=inquiry_type,
            status="open",
            notes=notes,
        )
        self.session.add(ticket)
        await self.session.flush()
        return ticket
