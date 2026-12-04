from decimal import Decimal
import json
from typing import Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product
from app.database.repository import ProductRepository


class ProductService:
    """Provides camera catalog lookups and grounding context for AI responses."""

    def __init__(self, session: AsyncSession) -> None:
        self._repo = ProductRepository(session)

    async def get_product(self, product_id: int) -> Optional[Product]:
        return await self._repo.get_by_id(product_id)

    async def list_by_category(
        self, category: str, limit: Optional[int] = 12
    ) -> Sequence[Product]:
        return await self._repo.list_active(category=category, limit=limit)

    async def list_by_budget(
        self,
        min_price: Optional[Decimal] = None,
        max_price: Optional[Decimal] = None,
        limit: int = 12,
    ) -> Sequence[Product]:
        return await self._repo.list_active(
            min_price=min_price,
            max_price=max_price,
            in_stock_only=False,
            exclude_unpriced=True,
            limit=limit,
        )

    async def list_categories(self) -> list[tuple[str, int]]:
        return await self._repo.list_categories()

    async def find_relevant_products(self, query: str, limit: int = 8) -> Sequence[Product]:
        """Find products matching the user's message, falling back to popular in-stock items."""
        matches = await self._repo.search(query=query, limit=limit)
        if matches:
            return matches
        return await self._repo.list_active(in_stock_only=True, limit=limit)

    def build_catalog_context(self, products: Sequence[Product]) -> str:
        """Serialize matching products into compact structured text for Gemini grounding."""
        if not products:
            return "No matching products currently in inventory."

        lines: list[str] = []
        for item in products:
            stock_status = f"In stock ({item.stock_qty} units)" if item.stock_qty > 0 else "Out of stock (pre-order available)"
            price_text = f"${item.price_usd:.2f}" if item.price_usd > 0 else "Contact staff for quote"
            specs_text = json.dumps(item.specs, ensure_ascii=False) if item.specs else "{}"
            lines.append(
                f"- SKU: {item.sku} | Name: {item.name} | Brand: {item.brand} | "
                f"Category: {item.category} | Price: {price_text} | "
                f"Stock: {stock_status} | Warranty: {item.warranty_months} months | "
                f"Specs: {specs_text} | Summary: {item.description_en}"
            )
        return "\n".join(lines)
