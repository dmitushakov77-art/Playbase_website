"""JSON API (§6 ТЗ-2): GET /api/courts с фильтрами.

Возвращает список кортов в JSON — используется фронтендом каталога (карта +
подгрузка «Показать ещё») и доступно внешним потребителям.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.db import session_scope
from app.queries import (
    CourtFilters,
    count_courts,
    court_to_dict,
    courts_for_map,
    get_court,
    search_courts,
)

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/courts")
async def list_courts(
    sport: str | None = Query(None, description="tennis | padel | (пусто = все)"),
    district: str | None = Query(None, description="north|south|west|east|center"),
    metro: str | None = Query(None, description="подстрока станции метро"),
    price_max: int | None = Query(None, ge=0, description="верхняя граница цены, ₽/час"),
    indoor: str | None = Query(None, description="indoor | outdoor | (пусто = все)"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    f = CourtFilters.from_query(
        sport=sport, district=district, metro=metro, price_max=price_max, indoor=indoor
    )
    async with session_scope() as session:
        total = await count_courts(session, f)
        courts = await search_courts(session, f, offset=offset, limit=limit)
    items = [court_to_dict(c) for c in courts]
    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "has_more": offset + len(items) < total,
        "items": items,
    }


@router.get("/courts/map")
async def courts_map(
    sport: str | None = Query(None),
    district: str | None = Query(None),
    metro: str | None = Query(None),
    price_max: int | None = Query(None, ge=0),
    indoor: str | None = Query(None),
):
    """Только корты с координатами — для пинов на карте (без пагинации)."""
    f = CourtFilters.from_query(
        sport=sport, district=district, metro=metro, price_max=price_max, indoor=indoor
    )
    async with session_scope() as session:
        courts = await courts_for_map(session, f, limit=get_settings().page_size * 100)
    return {"items": [court_to_dict(c) for c in courts]}


@router.get("/courts/{court_id}")
async def court_detail(court_id: int):
    async with session_scope() as session:
        court = await get_court(session, court_id)
    if court is None:
        raise HTTPException(status_code=404, detail="Корт не найден")
    return court_to_dict(court)
