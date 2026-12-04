from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import ConversationMessage, Customer, InquiryTicket
from app.database.repository import ConversationRepository, InquiryRepository


class ConversationService:
    """Logs chat turns and manages order, quote, and handoff tickets."""

    def __init__(self, session: AsyncSession) -> None:
        self._conv_repo = ConversationRepository(session)
        self._inquiry_repo = InquiryRepository(session)

    async def log_user_message(
        self,
        customer: Customer,
        chat_id: int,
        text: str,
        language: str,
        intent: Optional[str] = None,
    ) -> ConversationMessage:
        return await self._conv_repo.add_message(
            customer_id=customer.id,
            telegram_chat_id=chat_id,
            role="user",
            message_text=text,
            language=language,
            intent=intent,
        )

    async def log_assistant_message(
        self,
        customer: Customer,
        chat_id: int,
        text: str,
        language: str,
        intent: Optional[str] = None,
        gemini_interaction_id: Optional[str] = None,
    ) -> ConversationMessage:
        return await self._conv_repo.add_message(
            customer_id=customer.id,
            telegram_chat_id=chat_id,
            role="assistant",
            message_text=text,
            language=language,
            intent=intent,
            gemini_interaction_id=gemini_interaction_id,
        )

    async def get_recent_history(
        self, customer: Customer, limit: int = 8
    ) -> list[ConversationMessage]:
        return await self._conv_repo.get_recent_messages(customer.id, limit=limit)

    async def create_inquiry_ticket(
        self,
        customer: Customer,
        inquiry_type: str = "quote",
        product_id: Optional[int] = None,
        notes: str = "",
    ) -> InquiryTicket:
        return await self._inquiry_repo.create_ticket(
            customer_id=customer.id,
            inquiry_type=inquiry_type,
            product_id=product_id,
            notes=notes,
        )

    async def create_order_request(
        self, customer: Customer, product_id: int
    ) -> tuple[InquiryTicket, bool]:
        return await self._inquiry_repo.create_order_request(
            customer_id=customer.id,
            product_id=product_id,
        )
