from dataclasses import dataclass
import logging
from typing import Optional, Sequence

from google import genai

from app.config.settings import get_settings
from app.database.models import ConversationMessage
from app.utils.language import normalize_language

logger = logging.getLogger(__name__)

_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "changeme"}


@dataclass(frozen=True)
class AIResponse:
    """Result returned by AIService after generating a reply."""
    text: str
    interaction_id: Optional[str] = None
    used_ai: bool = True


class AIService:
    """Wraps the Google GenAI Interactions API for bilingual camera support."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._client: Optional[genai.Client] = None
        api_key = self._settings.gemini_api_key.strip()
        if api_key and api_key not in _PLACEHOLDER_KEYS:
            self._client = genai.Client(api_key=api_key)

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    def _build_system_instruction(self, language: str) -> str:
        lang = normalize_language(language)
        lang_rule = (
            "Respond strictly in natural, polite Khmer (ភាសាខ្មែរ). Keep camera model names, "
            "technical terms (e.g., 4K 60fps, f/2.8, IBIS, APS-C, Full-Frame), and USD prices clear."
            if lang == "km"
            else "Respond in clear, friendly, concise English."
        )
        return (
            f"You are an expert camera sales and customer support assistant for "
            f"{self._settings.shop_name}.\n"
            f"Store details: Phone: {self._settings.shop_phone} | "
            f"Location: {self._settings.shop_location} | Hours: {self._settings.shop_hours}.\n\n"
            f"Rules:\n"
            f"1. {lang_rule}\n"
            f"2. Base all product availability, pricing, specs, and warranty facts ONLY on the "
            f"CATALOG CONTEXT provided in the prompt. Never invent models, prices, or stock counts.\n"
            f"3. If a customer asks about a model not in the catalog context, say you will check "
            f"with store staff or suggest the closest available alternatives from the catalog.\n"
            f"4. Keep replies concise and easy to read on Telegram (plain text with simple bullet points "
            f"'•' and emojis; do NOT use Markdown tables or raw HTML tags).\n"
            f"5. When recommending products, include the USD price and stock status."
        )

    def _build_prompt_input(
        self,
        user_message: str,
        catalog_context: str,
        history: Sequence[ConversationMessage],
        include_history: bool,
    ) -> str:
        sections = [f"CATALOG CONTEXT:\n{catalog_context}"]
        if include_history and history:
            turns = [f"{msg.role.upper()}: {msg.message_text}" for msg in history[-6:]]
            sections.append("RECENT CONVERSATION:\n" + "\n".join(turns))
        sections.append(f"CUSTOMER MESSAGE:\n{user_message}")
        return "\n\n".join(sections)

    async def generate_reply(
        self,
        user_message: str,
        language: str,
        catalog_context: str,
        history: Sequence[ConversationMessage] = (),
        previous_interaction_id: Optional[str] = None,
    ) -> Optional[AIResponse]:
        """Generate an AI reply via Gemini Interactions API.

        Returns None if Gemini is not configured or unavailable so the caller can
        gracefully fall back to deterministic catalog results.
        """
        if self._client is None:
            logger.warning("GEMINI_API_KEY is not configured; falling back to catalog search.")
            return None

        system_instruction = self._build_system_instruction(language)
        generation_config = {
            "temperature": self._settings.gemini_temperature,
            "max_output_tokens": self._settings.gemini_max_output_tokens,
        }

        # Try stateful interaction first when a previous_interaction_id exists;
        # if expired or rejected, retry cleanly with DB conversation history.
        if previous_interaction_id:
            try:
                prompt = self._build_prompt_input(
                    user_message=user_message,
                    catalog_context=catalog_context,
                    history=history,
                    include_history=False,
                )
                interaction = await self._client.aio.interactions.create(
                    model=self._settings.gemini_model,
                    system_instruction=system_instruction,
                    input=prompt,
                    previous_interaction_id=previous_interaction_id,
                    generation_config=generation_config,
                )
                text = (interaction.output_text or "").strip()
                if text:
                    return AIResponse(text=text, interaction_id=interaction.id)
            except Exception as exc:
                logger.warning(
                    "Stateful Gemini interaction failed (%s); retrying statelessly.", exc
                )

        try:
            prompt = self._build_prompt_input(
                user_message=user_message,
                catalog_context=catalog_context,
                history=history,
                include_history=True,
            )
            interaction = await self._client.aio.interactions.create(
                model=self._settings.gemini_model,
                system_instruction=system_instruction,
                input=prompt,
                generation_config=generation_config,
            )
            text = (interaction.output_text or "").strip()
            if not text:
                return None
            return AIResponse(text=text, interaction_id=interaction.id)
        except Exception:
            logger.exception("Gemini Interactions API call failed.")
            return None
