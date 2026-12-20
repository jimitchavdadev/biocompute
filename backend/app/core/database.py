"""Async SQLAlchemy database setup."""
from __future__ import annotations

from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def build_engine(url: str | None = None):
    target = url or get_settings().database_url
    kwargs: dict = {"echo": False}
    if not target.startswith("sqlite"):
        kwargs["pool_pre_ping"] = True
    return create_async_engine(target, **kwargs)


engine = build_engine()
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
