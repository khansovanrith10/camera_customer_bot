from typing import Optional, Sequence

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from app.database.models import Product
from app.services.response_service import BotReply
from app.utils.language import CATEGORY_LABELS, get_category_label, normalize_language


def build_main_menu_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Build the main bilingual inline menu."""
    code = normalize_language(lang)
    if code == "km":
        rows = [
            [
                InlineKeyboardButton("📷 មើលប្រភេទកាមេរ៉ា", callback_data="menu:categories"),
                InlineKeyboardButton("💵 រកតាមថវិកា", callback_data="menu:budget"),
            ],
            [
                InlineKeyboardButton("🏪 ទីតាំង និងទំនាក់ទំនង", callback_data="menu:contact"),
                InlineKeyboardButton("🙋 ទាក់ទងបុគ្គលិក", callback_data="handoff:staff"),
            ],
            [
                InlineKeyboardButton("🌐 ភាសា / Language (ខ្មែរ)", callback_data="menu:language"),
            ],
        ]
    else:
        rows = [
            [
                InlineKeyboardButton("📷 Browse Categories", callback_data="menu:categories"),
                InlineKeyboardButton("💵 Filter by Budget", callback_data="menu:budget"),
            ],
            [
                InlineKeyboardButton("🏪 Store Info", callback_data="menu:contact"),
                InlineKeyboardButton("🙋 Talk to Staff", callback_data="handoff:staff"),
            ],
            [
                InlineKeyboardButton("🌐 Language / ភាសា (EN)", callback_data="menu:language"),
            ],
        ]
    return InlineKeyboardMarkup(rows)


def build_categories_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Build product category selection buttons."""
    code = normalize_language(lang)
    rows = [
        [InlineKeyboardButton(get_category_label(slug, code), callback_data=f"cat:{slug}")]
        for slug in CATEGORY_LABELS
    ]
    back_label = "⬅️ ត្រឡប់ក្រោយ" if code == "km" else "⬅️ Back to Menu"
    rows.append([InlineKeyboardButton(back_label, callback_data="menu:main")])
    return InlineKeyboardMarkup(rows)

def build_budget_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Build budget range filter buttons."""
    code = normalize_language(lang)
    if code == "km":
        rows = [
            [InlineKeyboardButton("ក្រោម $50", callback_data="budget:0:50")],
            [InlineKeyboardButton("$50 - $100", callback_data="budget:50:100")],
            [InlineKeyboardButton("លើសពី $100", callback_data="budget:100:999999")],
            [InlineKeyboardButton("⬅️ ត្រឡប់ក្រោយ", callback_data="menu:main")],
        ]
    else:
        rows = [
            [InlineKeyboardButton("Under $50", callback_data="budget:0:50")],
            [InlineKeyboardButton("$50 - $100", callback_data="budget:50:100")],
            [InlineKeyboardButton("Over $100", callback_data="budget:100:999999")],
            [InlineKeyboardButton("⬅️ Back to Menu", callback_data="menu:main")],
        ]
    return InlineKeyboardMarkup(rows)

def build_language_keyboard() -> InlineKeyboardMarkup:
    """Build language switcher buttons."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🇬🇧 English", callback_data="lang:en"),
                InlineKeyboardButton("🇰🇭 ភាសាខ្មែរ", callback_data="lang:km"),
            ],
            [InlineKeyboardButton("⬅️ Back / ត្រឡប់", callback_data="menu:main")],
        ]
    )
def build_product_list_keyboard(
    products: Sequence[Product], lang: str = "en"
) -> InlineKeyboardMarkup:
    """Build clickable buttons for each listed product plus navigation."""
    code = normalize_language(lang)
    rows: list[list[InlineKeyboardButton]] = []
    for product in products:
        if product.price_usd > 0:
            price_text = f"${product.price_usd:,.2f}".removesuffix(".00")
        else:
            price_text = "សួរតម្លៃ" if code == "km" else "Ask Price"
        label = f"📷 {product.name} ({price_text})"
        rows.append([InlineKeyboardButton(label, callback_data=f"prod:{product.id}")])
    nav_row = [
        InlineKeyboardButton(
            "📂 ប្រភេទ" if code == "km" else "📂 Categories",
            callback_data="menu:categories",
        ),
        InlineKeyboardButton(
            "🙋 ជួបបុគ្គលិក" if code == "km" else "🙋 Talk to Staff",
            callback_data="handoff:staff",
        ),
    ]
    rows.append(nav_row)
    return InlineKeyboardMarkup(rows)

def build_product_detail_keyboard(product: Product, lang: str = "en") -> InlineKeyboardMarkup:
    """Build action buttons for a specific camera/product card."""
    code = normalize_language(lang)
    if code == "km":
        rows = [
            [
                InlineKeyboardButton("💬 សួរ AI បន្ថែម", callback_data=f"ask:{product.id}"),
                InlineKeyboardButton("📝 ស្នើសុំតម្លៃ / កក់ទុក", callback_data=f"quote:{product.id}"),
            ],
            [
                InlineKeyboardButton("⬅️ ត្រឡប់ទៅប្រភេទ", callback_data=f"cat:{product.category}"),
                InlineKeyboardButton("🏠 ម៉ឺនុយដើម", callback_data="menu:main"),
            ],
            [
                InlineKeyboardButton(
                    "ស្នើសុំបញ្ជាទិញ",
                    callback_data=f"order:{product.id}",
                )
            ]
        ]
    else:
        rows = [
            [
                InlineKeyboardButton("💬 Ask AI Details", callback_data=f"ask:{product.id}"),
                InlineKeyboardButton("📝 Request Quote / Reserve", callback_data=f"quote:{product.id}"),
            ],
            [
                InlineKeyboardButton("⬅️ Back to Category", callback_data=f"cat:{product.category}"),
                InlineKeyboardButton("🏠 Main Menu", callback_data="menu:main"),
            ],
            [
                InlineKeyboardButton(
                    "Request Order",
                    callback_data=f"order:{product.id}",
                )
            ]
        ]
    return InlineKeyboardMarkup(rows)

def build_contact_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Build keyboard for store info & human escalation."""
    code = normalize_language(lang)
    staff_label = "🙋 ទាក់ទងបុគ្គលិក" if code == "km" else "🙋 Talk to Staff"
    menu_label = "🏠 ម៉ឺនុយដើម" if code == "km" else "🏠 Main Menu"
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(staff_label, callback_data="handoff:staff")],
            [InlineKeyboardButton(menu_label, callback_data="menu:main")],
        ]
    )

def keyboard_for_reply(reply: BotReply) -> Optional[InlineKeyboardMarkup]:
    """Select the appropriate inline keyboard for a ResponseService BotReply."""
    if reply.keyboard_mode == "main":
        return build_main_menu_keyboard(reply.language)
    if reply.keyboard_mode == "contact":
        return build_contact_keyboard(reply.language)
    if reply.keyboard_mode == "product_list" and reply.products:
        return build_product_list_keyboard(reply.products, reply.language)
    if reply.keyboard_mode == "product_detail" and reply.selected_product:
        return build_product_detail_keyboard(reply.selected_product, reply.language)
    if reply.keyboard_mode == "main_compact":
        return build_contact_keyboard(reply.language)
    return None
