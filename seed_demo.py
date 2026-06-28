"""Demo-seed для локального превью сайта на SQLite (НЕ для прода).

Наполняет базу из DATABASE_URL несколькими кортами, чтобы посмотреть сайт без
боевой PostgreSQL. Запуск:

    set DATABASE_URL=sqlite+aiosqlite:///./dev.sqlite   (Windows: $env:DATABASE_URL=...)
    python seed_demo.py
    uvicorn app.main:app --port 8000
    # открыть http://localhost:8000

В проде сайт читает реальную базу бота — этот скрипт там не нужен.
"""
import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.models import Base, Court

_DEMO = [
    dict(id=1, name="Теннисный центр «Спартак»", sport="tennis", metro="Сокольники",
         district="east", address="Майский просек, 7", phone="+7 495 120-58-38",
         website="https://tenniscentre-spartak.ru", hours="07:00–23:00",
         price_from=2200, price_to=5600, surface="hard", indoor="both", parking=True,
         lat=55.7905, lon=37.6790, schedule_api_id="900772", schedule_source="custom_api"),
    dict(id=2, name="Padel Friends Крылатское", sport="padel", metro="Крылатское",
         district="west", address="ул. Крылатская, 10", phone="+7 495 111-22-33",
         website="https://example.com", hours="08:00–23:00", price_from=2500,
         price_to=4500, surface="teraflex", indoor="indoor", parking=True,
         lat=55.7560, lon=37.4100),
    dict(id=3, name="Корты ВДНХ", sport="both", metro="ВДНХ", district="north",
         address="пр-т Мира, 119", hours="07:00–22:00", price_from=1200, price_to=3000,
         surface="clay", indoor="outdoor", parking=False, lat=55.8290, lon=37.6330),
    dict(id=4, name="Теннис Сити Юг", sport="tennis", metro="Аннино", district="south",
         price_from=1500, price_to=2800, surface="hard", indoor="indoor",
         phone="+7 495 444-55-66", lat=55.5980, lon=37.6020),
    dict(id=5, name="Падел Арена Центр", sport="padel", metro="Театральная",
         district="center", price_from=3000, price_to=5000, surface="teraflex",
         indoor="indoor", website="https://example.com", lat=55.7600, lon=37.6180),
    dict(id=6, name="Открытые корты Измайлово", sport="tennis", metro="Партизанская",
         district="east", price_from=800, price_to=1500, surface="clay",
         indoor="outdoor", lat=55.7940, lon=37.7490),
]


async def main():
    engine = create_async_engine(get_settings().database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    sm = async_sessionmaker(engine, expire_on_commit=False)
    async with sm() as s:
        s.add_all([Court(active=True, source="demo", **row) for row in _DEMO])
        await s.commit()
    await engine.dispose()
    print(f"seeded {len(_DEMO)} demo courts")


if __name__ == "__main__":
    asyncio.run(main())
