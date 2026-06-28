"""Запросы к ``courts`` (read-only): фильтры каталога, корт по id, статистика.

Логика фильтров согласована с ботом: sport «оба» подходит и теннису, и
паделу; indoor «оба» — и крытый, и открытый; цена — пересечение диапазонов.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Court

# --- человекочитаемые подписи (для карточек/детальной страницы) ---

SPORT_LABEL = {"tennis": "Теннис", "padel": "Падел", "both": "Теннис · Падел"}
SPORT_EMOJI = {"tennis": "🎾", "padel": "🏓", "both": "🎾🏓"}
INDOOR_LABEL = {"indoor": "Крытый", "outdoor": "Открытый", "both": "Крытый и открытый"}
SURFACE_LABEL = {"hard": "Хард", "clay": "Грунт", "teraflex": "Терафлекс"}
DISTRICT_LABEL = {
    "north": "Север",
    "south": "Юг",
    "west": "Запад",
    "east": "Восток",
    "center": "Центр",
}

DISTRICT_CODES = tuple(DISTRICT_LABEL.keys())


@dataclass(frozen=True)
class CourtFilters:
    """Фильтры каталога (§4.2 ТЗ-2)."""

    sport: str | None = None  # 'tennis' | 'padel' | None == все
    district: str | None = None  # код округа
    metro: str | None = None  # подстрока станции
    price_max: int | None = None  # верхняя граница цены
    indoor: str | None = None  # 'indoor' | 'outdoor' | None == все

    @classmethod
    def from_query(
        cls,
        *,
        sport: str | None = None,
        district: str | None = None,
        metro: str | None = None,
        price_max: int | None = None,
        indoor: str | None = None,
    ) -> CourtFilters:
        """Нормализует сырые query-параметры (пустые строки → None и т.п.)."""
        def clean(v: str | None) -> str | None:
            v = (v or "").strip()
            return v or None

        sport = clean(sport)
        if sport not in ("tennis", "padel"):
            sport = None
        district = clean(district)
        if district not in DISTRICT_CODES:
            district = None
        indoor = clean(indoor)
        if indoor not in ("indoor", "outdoor"):
            indoor = None
        return cls(
            sport=sport,
            district=district,
            metro=clean(metro),
            price_max=price_max if (price_max and price_max > 0) else None,
            indoor=indoor,
        )


def _conditions(f: CourtFilters) -> list[Any]:
    conds: list[Any] = [Court.active.is_(True)]
    if f.sport == "tennis":
        conds.append(Court.sport.in_(("tennis", "both")))
    elif f.sport == "padel":
        conds.append(Court.sport.in_(("padel", "both")))
    if f.district:
        conds.append(Court.district == f.district)
    if f.metro:
        conds.append(Court.metro.ilike(f"%{f.metro}%"))
    if f.indoor == "indoor":
        conds.append(Court.indoor.in_(("indoor", "both")))
    elif f.indoor == "outdoor":
        conds.append(Court.indoor.in_(("outdoor", "both")))
    if f.price_max is not None:
        conds.append(or_(Court.price_from.is_(None), Court.price_from <= f.price_max))
    return conds


def _order(stmt):
    return stmt.order_by(
        Court.price_from.asc().nulls_last(), Court.name.asc(), Court.id.asc()
    )


async def search_courts(
    session: AsyncSession, f: CourtFilters, *, offset: int = 0, limit: int = 20
) -> list[Court]:
    stmt = _order(select(Court).where(and_(*_conditions(f)))).offset(offset).limit(limit)
    return list((await session.execute(stmt)).scalars().all())


async def count_courts(session: AsyncSession, f: CourtFilters) -> int:
    stmt = select(func.count()).select_from(Court).where(and_(*_conditions(f)))
    return int((await session.execute(stmt)).scalar_one())


async def courts_for_map(
    session: AsyncSession, f: CourtFilters, *, limit: int = 1000
) -> list[Court]:
    """Корты с координатами для пинов на карте (по тем же фильтрам)."""
    conds = [*_conditions(f), Court.lat.is_not(None), Court.lon.is_not(None)]
    stmt = _order(select(Court).where(and_(*conds))).limit(limit)
    return list((await session.execute(stmt)).scalars().all())


async def get_court(session: AsyncSession, court_id: int) -> Court | None:
    stmt = select(Court).where(Court.id == court_id, Court.active.is_(True))
    return (await session.execute(stmt)).scalar_one_or_none()


@dataclass
class SiteStats:
    total: int  # всего активных кортов
    with_schedule: int  # с онлайн-расписанием (schedule_api_id)
    with_booking: int  # с онлайн-бронью/сайтом (website)


async def site_stats(session: AsyncSession) -> SiteStats:
    base = Court.active.is_(True)
    total = await session.scalar(select(func.count()).select_from(Court).where(base))
    with_sched = await session.scalar(
        select(func.count()).select_from(Court).where(base, Court.schedule_api_id.is_not(None))
    )
    with_book = await session.scalar(
        select(func.count()).select_from(Court).where(base, Court.website.is_not(None))
    )
    return SiteStats(int(total or 0), int(with_sched or 0), int(with_book or 0))


async def all_metros(session: AsyncSession) -> list[str]:
    """Уникальные станции метро активных кортов — для автокомплита фильтра."""
    stmt = (
        select(Court.metro)
        .where(Court.active.is_(True), Court.metro.is_not(None))
        .group_by(Court.metro)
        .order_by(Court.metro.asc())
    )
    return [m for m in (await session.execute(stmt)).scalars().all() if m]


def court_to_dict(c: Court) -> dict[str, Any]:
    """Сериализация для JSON API (§6) и пинов карты."""
    return {
        "id": c.id,
        "name": c.name,
        "sport": c.sport,
        "sport_label": SPORT_LABEL.get(c.sport, c.sport),
        "address": c.address,
        "metro": c.metro,
        "district": c.district,
        "district_label": DISTRICT_LABEL.get(c.district or "", c.district),
        "phone": c.phone,
        "website": c.website,
        "hours": c.hours,
        "price_from": c.price_from,
        "price_to": c.price_to,
        "surface": c.surface,
        "surface_label": SURFACE_LABEL.get(c.surface or "", c.surface),
        "indoor": c.indoor,
        "indoor_label": INDOOR_LABEL.get(c.indoor or "", c.indoor),
        "parking": c.parking,
        "lat": c.lat,
        "lon": c.lon,
        "has_schedule": bool(c.schedule_api_id),
        "url": f"/courts/{c.id}",
    }


def price_text(c: Court) -> str | None:
    if c.price_from is None and c.price_to is None:
        return None
    if c.price_from is not None and c.price_to is not None:
        if c.price_from == c.price_to:
            return f"{c.price_from} ₽/час"
        return f"{c.price_from}–{c.price_to} ₽/час"
    if c.price_from is not None:
        return f"от {c.price_from} ₽/час"
    return f"до {c.price_to} ₽/час"
