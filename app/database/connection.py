from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config.settings import get_settings
from app.database.models import Base

_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def get_engine() -> AsyncEngine:
    """Create or return the singleton async SQLAlchemy engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=False,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Create or return the singleton async session maker."""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield an async database session and commit/rollback safely."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Create database tables and apply additive schema migrations."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(
            text(
                "ALTER TABLE products "
                "ADD COLUMN IF NOT EXISTS image_filename VARCHAR(255)"
            )
        )
        await conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_open_order_request_per_customer_product "
                "ON inquiry_tickets (customer_id, product_id) "
                "WHERE inquiry_type = 'order_request' AND status = 'open'"
            )
        )
        await conn.execute(
            text(
                "UPDATE products "
                "SET image_filename = :replacement_filename "
                "WHERE sku = :sku AND image_filename = :oversized_filename"
            ),
            {
                "replacement_filename": (
                    "043 IMOU_Cruiser_Pano_Z_13MP_1080_1080 - Copy.png"
                ),
                "sku": "IMOU-CRUISER-PANO-Z-13MP",
                "oversized_filename": (
                    "042 IMOU_Cruiser_Pano_Z_13MP_1080_1080_202610002.png"
                ),
            },
        )
        await conn.execute(
            text(
                "UPDATE products "
                "SET image_filename = :image_filename "
                "WHERE sku = :sku AND image_filename IS NULL"
            ),
            {
                "image_filename": "015 DK2_2MP_Feature 1080_1080_202610002.png",
                "sku": "IMOU-RANGER2CPRO-5MP",
            },
        )

async def close_db() -> None:
    """Dispose the database engine and clear cached factories."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
    _session_factory = None
