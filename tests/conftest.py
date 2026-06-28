"""Фикстуры тестов: SQLite-база с сидом + httpx AsyncClient против ASGI-приложения.

DATABASE_URL подменяется на файловый SQLite ДО импорта app — приложение
поднимает свой движок на ту же базу, а мы её заранее наполняем кортами.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest_asyncio

_DB_FILE = Path(__file__).resolve().parent / "_test_site.sqlite"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB_FILE.as_posix()}"
os.environ.setdefault("YANDEX_MAPS_API_KEY", "")
os.environ.setdefault("SITE_BASE_URL", "https://test.local")

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from app.models import Base, Court  # noqa: E402


def _seed_rows() -> list[Court]:
    def c(**kw):
        base = dict(
            address=None, metro=None, phone=None, website=None, hours=None,
            price_from=None, price_to=None, surface=None, indoor=None, parking=None,
            district=None, lat=None, lon=None, source="test", schedule_api_id=None,
            schedule_source=None, active=True,
        )
        base.update(kw)
        return Court(**base)

    return [
        c(id=1, name="Tennis West Indoor", sport="tennis", indoor="indoor",
          price_from=1500, price_to=2500, metro="Крылатское", district="west",
          phone="+74951112233", website="https://a.example", lat=55.756, lon=37.41),
        c(id=2, name="Tennis West Outdoor", sport="tennis", indoor="outdoor",
          price_from=1000, price_to=2000, metro="Крылатское", district="west",
          lat=55.76, lon=37.42),
        c(id=3, name="Padel East", sport="padel", indoor="indoor",
          price_from=2000, price_to=4000, metro="Перово", district="east"),
        c(id=4, name="Both Center", sport="both", indoor="both",
          price_from=2500, price_to=5000, metro="Театральная", district="center",
          schedule_api_id="900772", schedule_source="custom_api",
          website="https://b.example", lat=55.76, lon=37.62),
        c(id=5, name="Inactive", sport="tennis", district="north", active=False),
    ]


@pytest_asyncio.fixture(scope="session")
async def _seeded_db():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    sm = async_sessionmaker(engine, expire_on_commit=False)
    async with sm() as s:
        s.add_all(_seed_rows())
        await s.commit()
    await engine.dispose()
    yield
    # Best-effort: на Windows файл может держать открытым движок приложения
    # (lifespan не запускается под ASGITransport). Файл в .gitignore.
    try:
        _DB_FILE.unlink()
    except OSError:
        pass


@pytest_asyncio.fixture
async def client(_seeded_db):
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
