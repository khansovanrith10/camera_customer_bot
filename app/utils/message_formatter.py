from decimal import Decimal
import html
from typing import Sequence

from app.database.models import InquiryTicket, Product
from app.utils.language import get_category_label, normalize_language, t

TELEGRAM_MAX_MESSAGE_LENGTH = 4096


def escape_html(value: object) -> str:
    """Escape dynamic text safely for Telegram HTML parse mode."""
    return html.escape(str(value), quote=False)


def split_telegram_message(text: str, max_length: int = TELEGRAM_MAX_MESSAGE_LENGTH) -> list[str]:
    """Split a long reply into Telegram-safe chunks preserving line boundaries."""
    if len(text) <= max_length:
        return [text]

    chunks: list[str] = []
    remaining = text
    while len(remaining) > max_length:
        split_at = remaining.rfind("\n", 0, max_length)
        if split_at <= 0:
            split_at = remaining.rfind(" ", 0, max_length)
        if split_at <= 0:
            split_at = max_length
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()

    if remaining:
        chunks.append(remaining)
    return chunks


def format_price_label(price_usd: Decimal, lang: str) -> str:
    """Format product price or quote prompt when price is not yet set."""
    if price_usd > 0:
        return f"${price_usd:,.2f}"
    return "ទាក់ទងសួរតម្លៃ" if normalize_language(lang) == "km" else "Contact for price"


def format_stock_badge(stock_qty: int, lang: str) -> str:
    """Format stock availability badge in English or Khmer."""
    code = normalize_language(lang)
    if stock_qty > 0:
        return f"✅ មានក្នុងស្តុក ({stock_qty})" if code == "km" else f"✅ In Stock ({stock_qty})"
    return "⏳ អស់ស្តុក (អាចកុម្ម៉ង់បាន)" if code == "km" else "⏳ Out of Stock (Pre-order)"


def format_product_card(product: Product, lang: str = "en") -> str:
    """Format a detailed HTML card for a single camera/lens/accessory."""
    code = normalize_language(lang)
    title = product.name_km if (code == "km" and product.name_km) else product.name
    description = (
        product.description_km
        if (code == "km" and product.description_km)
        else product.description_en
    )
    category_label = get_category_label(product.category, code)
    stock_badge = format_stock_badge(product.stock_qty, code)

    lines = [
        f"📷 <b>{escape_html(title)}</b>",
        f"🏷 <code>{escape_html(product.sku)}</code> | {escape_html(product.brand)} | {escape_html(category_label)}",
        f"💵 <b>{format_price_label(product.price_usd, code)}</b>  •  {stock_badge}",
    ]

    if code == "km":
        lines.append(f"🛡 ការធានា៖ {product.warranty_months} ខែ")
    else:
        lines.append(f"🛡 Warranty: {product.warranty_months} months")

    if product.specs:
        spec_items = [
            f"• <b>{escape_html(str(k).replace('_', ' ').title())}:</b> {escape_html(v)}"
            for k, v in list(product.specs.items())[:6]
        ]
        if spec_items:
            lines.append("")
            lines.extend(spec_items)

    if description:
        lines.extend(["", escape_html(description)])

    return "\n".join(lines)


def format_product_list(
    products: Sequence[Product],
    lang: str = "en",
    header: str | None = None,
) -> str:
    """Format a compact list of products."""
    if not products:
        return t("no_products", lang)

    code = normalize_language(lang)
    lines: list[str] = []
    if header:
        lines.append(header)
        lines.append("")

    for idx, product in enumerate(products, start=1):
        title = product.name_km if (code == "km" and product.name_km) else product.name
        stock_text = (
            f"ស្តុក {product.stock_qty}" if code == "km" else f"{product.stock_qty} left"
        ) if product.stock_qty > 0 else ("អស់ស្តុក" if code == "km" else "Out of stock")
        lines.append(
            f"{idx}. <b>{escape_html(title)}</b> — <b>{format_price_label(product.price_usd, code)}</b> ({stock_text})"
        )

    return "\n".join(lines)


def format_ticket_confirmation(
    ticket: InquiryTicket,
    lang: str,
    shop_name: str,
    shop_phone: str,
    product: Product | None = None,
) -> str:
    """Format confirmation text for quote or human handoff tickets."""
    if ticket.inquiry_type == "human_handoff":
        return t(
            "handoff_created",
            lang,
            ticket_id=ticket.id,
            shop_name=escape_html(shop_name),
            shop_phone=escape_html(shop_phone),
        )

    subject = product.name if product else (ticket.notes or "Camera Inquiry")
    return t(
        "quote_created",
        lang,
        ticket_id=ticket.id,
        subject=escape_html(subject),
        shop_phone=escape_html(shop_phone),
    )
