import asyncio
from dataclasses import dataclass
import logging
from typing import Optional, Sequence

from google import genai
from google.genai import types

from app.config.settings import get_settings
from app.database.models import ConversationMessage
from app.utils.language import normalize_language

logger = logging.getLogger(__name__)

_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "changeme"}
_GEMINI_HTTP_TIMEOUT_MS = 25_000
_GEMINI_CALL_TIMEOUT_SECONDS = 30.0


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
            recent = list(history)
            if (
                recent
                and recent[-1].role == "user"
                and recent[-1].message_text == user_message
            ):
                recent = recent[:-1]
            if recent:
                turns = [f"{msg.role.upper()}: {msg.message_text}" for msg in recent[-6:]]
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
        """Generate an AI reply via Gemini generate_content API.

        Returns None if Gemini is not configured or unavailable so the caller can
        gracefully fall back to deterministic catalog results.
        """
        if self._client is None:
            logger.warning("GEMINI_API_KEY is not configured; falling back to catalog search.")
            return None

        system_instruction = self._build_system_instruction(language)
        prompt = self._build_prompt_input(
            user_message=user_message,
            catalog_context=catalog_context,
            history=history,
            include_history=True,
        )
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=self._settings.gemini_temperature,
            max_output_tokens=self._settings.gemini_max_output_tokens,
            http_options=types.HttpOptions(timeout=_GEMINI_HTTP_TIMEOUT_MS),
        )

        try:
            response = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self._settings.gemini_model,
                    contents=prompt,
                    config=config,
                ),
                timeout=_GEMINI_CALL_TIMEOUT_SECONDS,
            )
            text = (response.text or "").strip()
            if not text:
                return None
            return AIResponse(text=text, interaction_id=None)
        except asyncio.TimeoutError:
            logger.warning(
                "Gemini API call timed out after %.1fs; falling back to catalog search.",
                _GEMINI_CALL_TIMEOUT_SECONDS,
            )
            return None
        except Exception:
            logger.exception("Gemini generate_content API call failed.")
            return None
