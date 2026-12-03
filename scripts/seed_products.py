import asyncio
from decimal import Decimal
from pathlib import Path
import sys

# Support running either as `python -m scripts.seed_products` or `python scripts/seed_products.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database.connection import close_db, get_session, init_db
from app.database.repository import ProductRepository

SAMPLE_PRODUCTS = [
    {
        "sku": "SONY-A7M4-BODY",
        "name": "Sony Alpha A7 IV (Body Only)",
        "name_km": "កាមេរ៉ា Sony Alpha A7 IV (តួកាមេរ៉ា)",
        "brand": "Sony",
        "category": "mirrorless",
        "price_usd": Decimal("2399.00"),
        "stock_qty": 5,
        "warranty_months": 12,
        "specs": {
            "sensor": "33MP Full-Frame Exmor R CMOS",
            "video": "4K 60fps 10-bit 4:2:2",
            "mount": "Sony E-mount",
            "stabilization": "5-axis IBIS (5.5 stops)",
            "autofocus": "759-point Hybrid AF + Real-time Eye AF",
        },
        "description_en": "Versatile full-frame hybrid mirrorless camera ideal for weddings, portraits, and 4K commercial video.",
        "description_km": "កាមេរ៉ា Full-Frame Mirrorless កម្រិតអាជីព ស័ក្តិសមសម្រាប់ថតមង្គលការ រូបភាព និងវីដេអូ 4K។",
        "is_active": True,
    },
    {
        "sku": "SONY-ZVE10M2-KIT",
        "name": "Sony ZV-E10 II + 16-50mm Kit",
        "name_km": "កាមេរ៉ា Sony ZV-E10 II + លែន 16-50mm",
        "brand": "Sony",
        "category": "mirrorless",
        "price_usd": Decimal("1099.00"),
        "stock_qty": 8,
        "warranty_months": 12,
        "specs": {
            "sensor": "26MP APS-C Exmor R CMOS",
            "video": "4K 60fps 10-bit",
            "mount": "Sony E-mount",
            "screen": "Vari-angle touchscreen LCD",
            "weight": "377g",
        },
        "description_en": "Compact vlogging and content creation camera with directional 3-capsule mic and product showcase mode.",
        "description_km": "កាមេរ៉ាតូចស្រាលសម្រាប់អ្នកធ្វើ Vlog និងមាតិកាអនឡាញ មានមុខងារចាប់ផ្ទៃមុខ និងបង្ហាញផលិតផលរហ័ស។",
        "is_active": True,
    },
    {
        "sku": "CANON-R6M2-BODY",
        "name": "Canon EOS R6 Mark II (Body Only)",
        "name_km": "កាមេរ៉ា Canon EOS R6 Mark II (តួកាមេរ៉ា)",
        "brand": "Canon",
        "category": "mirrorless",
        "price_usd": Decimal("2199.00"),
        "stock_qty": 4,
        "warranty_months": 12,
        "specs": {
            "sensor": "24.2MP Full-Frame CMOS",
            "video": "4K 60fps oversampled (6K RAW external)",
            "mount": "Canon RF-mount",
            "burst": "40 fps electronic shutter",
            "stabilization": "Up to 8-stop coordinated IS",
        },
        "description_en": "High-speed full-frame camera with Dual Pixel CMOS AF II for events, sports, and low-light photography.",
        "description_km": "កាមេរ៉ា Full-Frame ល្បឿនលឿន ផ្តោតច្បាស់រហ័ស ល្អឥតខ្ចោះសម្រាប់ថតព្រឹត្តិការណ៍ កីឡា និងកន្លែងពន្លឺតិច។",
        "is_active": True,
    },
    {
        "sku": "FUJI-XT5-BODY",
        "name": "Fujifilm X-T5 (Body Only)",
        "name_km": "កាមេរ៉ា Fujifilm X-T5 (តួកាមេរ៉ា)",
        "brand": "Fujifilm",
        "category": "mirrorless",
        "price_usd": Decimal("1699.00"),
        "stock_qty": 3,
        "warranty_months": 12,
        "specs": {
            "sensor": "40.2MP APS-C X-Trans CMOS 5 HR",
            "video": "6.2K 30fps / 4K 60fps",
            "mount": "Fujifilm X-mount",
            "stabilization": "7-stop 5-axis IBIS",
            "film_simulations": "19 classic Fujifilm simulations",
        },
        "description_en": "Classic dial-driven photography powerhouse with 40MP resolution and iconic Fujifilm color science.",
        "description_km": "កាមេរ៉ាបែបបុរាណទំនើប កម្រិត 40MP ជាមួយពណ៌ Film Simulation ដ៏ស្រស់ស្អាតសម្រាប់ការថតរូប និងការធ្វើដំណើរ។",
        "is_active": True,
    },
    {
        "sku": "CANON-90D-KIT",
        "name": "Canon EOS 90D + 18-135mm USM Kit",
        "name_km": "កាមេរ៉ា Canon EOS 90D + លែន 18-135mm",
        "brand": "Canon",
        "category": "dslr",
        "price_usd": Decimal("1349.00"),
        "stock_qty": 2,
        "warranty_months": 12,
        "specs": {
            "sensor": "32.5MP APS-C CMOS",
            "video": "4K 30fps uncropped",
            "mount": "Canon EF / EF-S",
            "battery_life": "Approx. 1,300 shots per charge",
        },
        "description_en": "Reliable DSLR with long battery life and versatile zoom lens for studio, outdoor, and wildlife shooting.",
        "description_km": "កាមេរ៉ា DSLR កាន់ថ្មបានយូរ មកជាមួយលែនហ្ស៊ូម 18-135mm ងាយស្រួលប្រើប្រាស់គ្រប់ស្ថានភាព។",
        "is_active": True,
    },
    {
        "sku": "SIGMA-2470-ART-E",
        "name": "Sigma 24-70mm f/2.8 DG DN II Art (Sony E)",
        "name_km": "លែន Sigma 24-70mm f/2.8 DG DN II Art (Sony E)",
        "brand": "Sigma",
        "category": "lens",
        "price_usd": Decimal("1199.00"),
        "stock_qty": 6,
        "warranty_months": 24,
        "specs": {
            "focal_length": "24-70mm",
            "aperture": "f/2.8 constant",
            "mount": "Sony E-mount",
            "filter_size": "82mm",
        },
        "description_en": "Flagship standard zoom lens with razor-sharp optics, fast HLA autofocus, and f/2.8 bokeh.",
        "description_km": "លែនស្តង់ដារកម្រិត Art ច្បាស់ខ្លាំង f/2.8 ស័ក្តិសមបំផុតសម្រាប់ថតមង្គលការ និងការងារពាណិជ្ជកម្ម។",
        "is_active": True,
    },
    {
        "sku": "SONY-50F18-FE",
        "name": "Sony FE 50mm f/1.8 Prime Lens",
        "name_km": "លែន Sony FE 50mm f/1.8",
        "brand": "Sony",
        "category": "lens",
        "price_usd": Decimal("248.00"),
        "stock_qty": 12,
        "warranty_months": 12,
        "specs": {
            "focal_length": "50mm",
            "aperture": "f/1.8",
            "mount": "Sony E-mount (Full-Frame)",
            "weight": "186g",
        },
        "description_en": "Lightweight, affordable portrait prime lens delivering creamy background blur.",
        "description_km": "លែន 50mm តម្លៃសមរម្យ ទម្ងន់ស្រាល ផ្តល់ Background ព្រាលស្អាតសម្រាប់ថតរូប Portrait។",
        "is_active": True,
    },
    {
        "sku": "DJI-OSMO-POCKET3",
        "name": "DJI Osmo Pocket 3 Creator Combo",
        "name_km": "កាមេរ៉ា DJI Osmo Pocket 3 Creator Combo",
        "brand": "DJI",
        "category": "action_drone",
        "price_usd": Decimal("669.00"),
        "stock_qty": 9,
        "warranty_months": 12,
        "specs": {
            "sensor": "1-inch CMOS",
            "video": "4K 120fps",
            "stabilization": "3-axis mechanical gimbal",
            "included": "DJI Mic 2 transmitter, battery handle, wide lens",
        },
        "description_en": "Pocket-sized 1-inch sensor gimbal camera with wireless mic included — favorite for travel vloggers.",
        "description_km": "កាមេរ៉ា Gimbal តូចដាក់តាមហោប៉ៅ ថតវីដេអូរលូនស្អាត 4K និងមានម៉ៃក្រូហ្វូនឥតខ្សែភ្ជាប់មកជាមួយ។",
        "is_active": True,
    },
    {
        "sku": "GOPRO-HERO13-BLK",
        "name": "GoPro HERO13 Black",
        "name_km": "កាមេរ៉ា GoPro HERO13 Black",
        "brand": "GoPro",
        "category": "action_drone",
        "price_usd": Decimal("399.00"),
        "stock_qty": 7,
        "warranty_months": 12,
        "specs": {
            "video": "5.3K 60fps / 4K 120fps",
            "waterproof": "10m without housing",
            "stabilization": "HyperSmooth 6.0",
        },
        "description_en": "Rugged waterproof action camera with HB-Series lens mod support and long-lasting Enduro battery.",
        "description_km": "កាមេរ៉ា Action ធន់នឹងទឹកជម្រៅ 10 ម៉ែត្រ និងរញ្ជួយតិចបំផុត សម្រាប់កីឡា និងដំណើរផ្សងព្រេង។",
        "is_active": True,
    },
    {
        "sku": "SANDISK-128GB-V60",
        "name": "SanDisk Extreme PRO 128GB SDXC UHS-II (V60)",
        "name_km": "មេម៉ូរីកាត SanDisk Extreme PRO 128GB V60",
        "brand": "SanDisk",
        "category": "accessory",
        "price_usd": Decimal("49.00"),
        "stock_qty": 25,
        "warranty_months": 24,
        "specs": {
            "capacity": "128GB",
            "read_speed": "280 MB/s",
            "video_class": "V60 UHS-II",
        },
        "description_en": "High-speed UHS-II SD card built for 4K 10-bit video recording and rapid burst photography.",
        "description_km": "មេម៉ូរីកាតល្បឿនលឿន V60 សម្រាប់ថតវីដេអូ 4K និងរូបភាពបន្តបន្ទាប់ដោយមិនរអាក់រអួល។",
        "is_active": True,
    },
]


async def seed() -> None:
    await init_db()
    async with get_session() as session:
        repo = ProductRepository(session)
        for item in SAMPLE_PRODUCTS:
            await repo.upsert_by_sku(item)
    await close_db()
    print(f"Seeded {len(SAMPLE_PRODUCTS)} camera store products successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
