import re
from typing import Literal

LanguageCode = Literal["en", "km"]

_KHMER_CHAR_RE = re.compile(r"[\u1780-\u17FF\u19E0-\u19FF]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")

CATEGORY_LABELS: dict[str, dict[str, str]] = {
    "camera": {"en": "Cameras", "km": "កាមេរ៉ា "},
    "networking": {"en": "Networking", "km": "ឧបករណ៍បណ្ដាញ"},
    "network_cable": {"en": "Network cable", "km": "ខ្សែបណ្ដាញ"},
    "micro_memmory": {"en": "Micro Memory", "km": "ម៉េម៉ូរី​ស"},
    "accessory": {"en": "Accessories", "km": "គ្រឿងបន្ថែម (Accessories)"},
}

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "welcome": (
            "👋 Welcome to <b>{shop_name}</b>!\n\n"
            "I'm your AI camera assistant. Ask me anything about cameras, lenses, "
            "stock availability, prices, or recommendations — in <b>English</b> or <b>ភាសាខ្មែរ</b>.\n\n"
            "Choose an option below or simply type your question:"
        ),
        "help": (
            "📷 <b>How I can help you:</b>\n"
            "• Ask about any camera model, lens, or specs (e.g. <i>\"Sony A7 IV price?\"</i>)\n"
            "• Ask for recommendations by budget or use-case (vlog, wedding, travel)\n"
            "• Browse categories or filter by budget using the buttons below\n\n"
            "<b>Commands:</b>\n"
            "/start - Main menu\n"
            "/catalog - Browse camera categories\n"
            "/language - Switch English / ខ្មែរ\n"
            "/contact - Store phone, location & hours\n"
            "/reset - Clear chat context\n"
            "/help - Show this help message"
        ),
        "choose_category": "📂 <b>Select a product category:</b>",
        "choose_budget": "💵 <b>Select your budget range (USD):</b>",
        "choose_language": "🌐 <b>Choose your preferred language:</b>",
        "language_updated": "✅ Language switched to <b>English</b>. Feel free to ask me anything!",
        "context_reset": "🔄 Conversation context has been reset. How can I help you today?",
        "contact_info": (
            "🏪 <b>{shop_name}</b>\n"
            "📞 Phone: {shop_phone}\n"
            "📍 Location: {shop_location}\n"
            "🕒 Hours: {shop_hours}\n\n"
            "Need a human specialist? Tap <b>Talk to Staff</b> below."
        ),
        "no_products": "😕 No matching products found right now. Try another keyword or contact our staff.",
        "product_not_found": "⚠️ That product is no longer available.",
        "ask_about_prompt": (
            "💬 Tell me what you'd like to know about <b>{product_name}</b> "
            "(for example: video specs, lens compatibility, or installment/warranty)."
        ),
        "quote_created": (
            "✅ <b>Request received!</b> (Ticket #{ticket_id})\n"
            "Our sales team will follow up with you shortly regarding <b>{subject}</b>.\n\n"
            "📞 Urgent? Call us at {shop_phone}"
        ),
        "order_request_created": (
            "✅ <b>Order request sent!</b> (Ticket #{ticket_id})\n"
            "Staff will confirm availability and payment details for <b>{product_name}</b>. "
            "No payment has been taken."
        ),
        "order_request_exists": (
            "ℹ️ You already have an open order request for <b>{product_name}</b> "
            "(Ticket #{ticket_id}). No additional request or payment was made."
        ),
        "order_request_private_chat": (
            "Please open a private chat with me to receive details about your request."
        ),
        "handoff_created": (
            "🙋 <b>Staff notified!</b> (Ticket #{ticket_id})\n"
            "A human specialist from <b>{shop_name}</b> will reply to you here soon.\n"
            "📞 Or call us directly: {shop_phone}"
        ),
        "ai_fallback": (
            "I'm currently checking our catalog manually. Here are matching items I found, "
            "or you can tap <b>Talk to Staff</b> for immediate help:"
        ),
        "error_generic": "⚠️ Sorry, something went wrong. Please try again in a moment.",
    },
    "km": {
        "welcome": (
            "👋 សូមស្វាគមន៍មកកាន់ <b>{shop_name}</b>!\n\n"
            "ខ្ញុំជាជំនួយការ AI ផ្នែកកាមេរ៉ារបស់ហាង។ លោកអ្នកអាចសួរព័ត៌មានអំពីកាមេរ៉ា តម្លៃ "
            "ស្តុកទំនិញ ឬសុំការណែនាំជា <b>ភាសាខ្មែរ</b> ឬ <b>English</b> បាន។\n\n"
            "សូមជ្រើសរើសម៉ឺនុយខាងក្រោម ឬវាយសំណួររបស់លោកអ្នកផ្ទាល់៖"
        ),
        "help": (
            "📷 <b>របៀបប្រើប្រាស់ជំនួយការហាង៖</b>\n"
            "• សួរអំពីម៉ូដែលកាមេរ៉ា លែន ឬលក្ខណៈសម្បត្តិ (ឧ. <i>\"Sony A7 IV តម្លៃប៉ុន្មាន?\"</i>)\n"
            "• សុំការណែនាំតាមថវិកា ឬការប្រើប្រាស់ (Vlog, ការងារមង្គលការ, ដើរលេង)\n"
            "• មើលប្រភេទទំនិញ ឬរកតាមថវិកាតាមប៊ូតុងខាងក្រោម\n\n"
            "<b>ពាក្យបញ្ជា៖</b>\n"
            "/start - ម៉ឺនុយដើម\n"
            "/catalog - មើលប្រភេទទំនិញ\n"
            "/language - ប្តូរភាសា (ខ្មែរ / English)\n"
            "/contact - លេខទូរស័ព្ទ និងទីតាំងហាង\n"
            "/reset - ចាប់ផ្តើមសន្ទនាថ្មី\n"
            "/help - បង្ហាញជំនួយ"
        ),
        "choose_category": "📂 <b>សូមជ្រើសរើសប្រភេទទំនិញ៖</b>",
        "choose_budget": "💵 <b>សូមជ្រើសរើសកម្រិតថវិកា (USD)៖</b>",
        "choose_language": "🌐 <b>សូមជ្រើសរើសភាសា៖</b>",
        "language_updated": "✅ បានប្តូរភាសាទៅជា <b>ភាសាខ្មែរ</b> រួចរាល់! សូមសួរសំណួររបស់លោកអ្នក។",
        "context_reset": "🔄 បានសម្អាតប្រវត្តិសន្ទនារួចរាល់។ តើខ្ញុំអាចជួយអ្វីលោកអ្នកបាននៅថ្ងៃនេះ?",
        "contact_info": (
            "🏪 <b>{shop_name}</b>\n"
            "📞 ទូរស័ព្ទ៖ {shop_phone}\n"
            "📍 ទីតាំង៖ {shop_location}\n"
            "🕒 ម៉ោងបើក៖ {shop_hours}\n\n"
            "ត្រូវការជួបបុគ្គលិកផ្ទាល់? សូមចុច <b>ទាក់ទងបុគ្គលិក</b> ខាងក្រោម។"
        ),
        "no_products": "😕 មិនទាន់មានទំនិញត្រូវនឹងការស្វែងរកនេះទេ។ សូមសាកល្បងពាក្យផ្សេង ឬទាក់ទងបុគ្គលិកហាង។",
        "product_not_found": "⚠️ ទំនិញនេះមិនមាននៅក្នុងបញ្ជីទៀតទេ។",
        "ask_about_prompt": (
            "💬 សូមសរសេរសំណួររបស់លោកអ្នកអំពី <b>{product_name}</b> "
            "(ឧទាហរណ៍៖ លក្ខណៈវីដេអូ លែនដែលត្រូវគ្នា ឬការធានា)។"
        ),
        "quote_created": (
            "✅ <b>ទទួលបានសំណើរួចរាល់!</b> (លេខសំបុត្រ #{ticket_id})\n"
            "ក្រុមការងារលក់របស់យើងនឹងទាក់ទងទៅលោកអ្នកវិញឆាប់ៗអំពី <b>{subject}</b>។\n\n"
            "📞 បន្ទាន់? សូមទូរស័ព្ទមក {shop_phone}"
        ),
        "order_request_created": (
            "✅ បានទទួលសំណើបញ្ជាទិញហើយ! (លេខសំណើ #{ticket_id})\n"
            "បុគ្គលិកនឹងបញ្ជាក់អំពីស្តុក និងព័ត៌មានបង់ប្រាក់សម្រាប់ <b>{product_name}</b>។ "
            "មិនទាន់មានការបង់ប្រាក់ទេ។"
        ),
        "order_request_exists": (
            "ℹ️ មានសំណើបញ្ជាទិញកំពុងដំណើរការសម្រាប់ <b>{product_name}</b> រួចហើយ "
            "(លេខសំណើ #{ticket_id})។ មិនបានបង្កើតសំណើថ្មី ឬទទួលការបង់ប្រាក់ទេ។"
        ),
        "order_request_private_chat": (
            "សូមបើកសន្ទនាឯកជនជាមួយខ្ញុំ ដើម្បីទទួលព័ត៌មានលម្អិតអំពីសំណើរបស់អ្នក។"
        ),
        "handoff_created": (
            "🙋 <b>បានជូនដំណឹងដល់បុគ្គលិករួចរាល់!</b> (លេខសំបុត្រ #{ticket_id})\n"
            "បុគ្គលិកជំនាញរបស់ <b>{shop_name}</b> នឹងឆ្លើយតបមកលោកអ្នកនៅទីនេះក្នុងពេលឆាប់ៗ។\n"
            "📞 ឬទូរស័ព្ទផ្ទាល់៖ {shop_phone}"
        ),
        "ai_fallback": (
            "នេះជាទំនិញដែលខ្ញុំរកឃើញក្នុងបញ្ជីហាងសម្រាប់លោកអ្នក ឬលោកអ្នកអាចចុច <b>ទាក់ទងបុគ្គលិក</b> ដើម្បីសាកសួរបន្ថែម៖"
        ),
        "error_generic": "⚠️ សូមអភ័យទោស មានបញ្ហាបច្ចេកទេសបន្តិចបន្តួច។ សូមព្យាយាមម្តងទៀត។",
    },
}


def normalize_language(lang: str | None, default: LanguageCode = "en") -> LanguageCode:
    """Normalize arbitrary language tag to 'en' or 'km'."""
    if lang and lang.lower().startswith("km"):
        return "km"
    if lang and lang.lower().startswith("en"):
        return "en"
    return default


def detect_language(text: str | None, fallback: str = "en") -> LanguageCode:
    """Detect whether incoming text is Khmer ('km') or English ('en').

    Any clear Khmer script presence classifies the message as Khmer so mixed
    queries like 'Sony A7 IV តម្លៃប៉ុន្មាន?' receive a Khmer response.
    """
    base = normalize_language(fallback)
    if not text or not text.strip():
        return base

    khmer_count = len(_KHMER_CHAR_RE.findall(text))
    if khmer_count >= 2:
        return "km"

    latin_count = len(_LATIN_CHAR_RE.findall(text))
    if khmer_count > 0 and khmer_count >= latin_count:
        return "km"
    if latin_count > 0:
        return "en"
    return base


def get_category_label(category: str, lang: str) -> str:
    """Return a localized category label."""
    code = normalize_language(lang)
    entry = CATEGORY_LABELS.get(category)
    if entry:
        return entry.get(code, category)
    return category.replace("_", " ").title()


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Lookup a localized UI text template and format placeholders."""
    code = normalize_language(lang)
    template = TEXTS.get(code, TEXTS["en"]).get(key) or TEXTS["en"].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template
