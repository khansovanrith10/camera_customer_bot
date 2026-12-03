from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.database.models import Customer
from app.database.repository import CustomerRepository
from app.utils.language import normalize_language


class CustomerService:
    """Manages customer profiles, language preferences, and AI session pointers."""

    def __init__(self, session: AsyncSession) -> None:
        self._repo = CustomerRepository(session)
        self._settings = get_settings()

    async def get_or_register(
        self,
        telegram_user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> Customer:
        """Fetch an existing customer or create one with default settings."""
        default_lang = normalize_language(self._settings.default_language)
        return await self._repo.upsert(
            telegram_user_id=telegram_user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            default_language=default_lang,
        )

    async def set_language(self, customer: Customer, language: str) -> Customer:
        """Persist the customer's preferred language ('en' or 'km')."""
        normalized = normalize_language(language)
        return await self._repo.update_language(customer, normalized)

    async def save_interaction_id(
        self, customer: Customer, interaction_id: Optional[str]
    ) -> Customer:
        """Store the latest Gemini interaction ID for stateful follow-up turns."""
        return await self._repo.update_interaction_id(customer, interaction_id)

    async def reset_ai_context(self, customer: Customer) -> Customer:
        """Clear the stateful Gemini interaction pointer for a fresh conversation."""
        return await self._repo.update_interaction_id(customer, None)
