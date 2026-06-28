"""HTML-страницы сайта (§4 ТЗ-2): главная, каталог, корт, о нас + SEO-роуты."""
from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from app.config import get_settings
from app.db import session_scope
from app.queries import (
    DISTRICT_LABEL,
    CourtFilters,
    all_metros,
    count_courts,
    get_court,
    search_courts,
    site_stats,
)
from app.templating import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    async with session_scope() as session:
        stats = await site_stats(session)
    return templates.TemplateResponse(
        request, "index.html", {"stats": stats, "page_title": None}
    )


@router.get("/courts", response_class=HTMLResponse)
async def catalog(
    request: Request,
    sport: str | None = Query(None),
    district: str | None = Query(None),
    metro: str | None = Query(None),
    price_max: int | None = Query(None, ge=0),
    indoor: str | None = Query(None),
):
    settings = get_settings()
    f = CourtFilters.from_query(
        sport=sport, district=district, metro=metro, price_max=price_max, indoor=indoor
    )
    async with session_scope() as session:
        total = await count_courts(session, f)
        courts = await search_courts(session, f, offset=0, limit=settings.page_size)
        metros = await all_metros(session)
    return templates.TemplateResponse(
        request,
        "courts.html",
        {
            "courts": courts,
            "total": total,
            "has_more": len(courts) < total,
            "page_size": settings.page_size,
            "metros": metros,
            "districts": DISTRICT_LABEL,
            "f": f,
            "page_title": "Каталог кортов",
        },
    )


@router.get("/courts/{court_id}", response_class=HTMLResponse)
async def court_page(request: Request, court_id: int):
    async with session_scope() as session:
        court = await get_court(session, court_id)
    if court is None:
        return templates.TemplateResponse(
            request, "404.html", {"page_title": "Корт не найден"}, status_code=404
        )
    return templates.TemplateResponse(
        request, "court.html", {"court": court, "page_title": court.name}
    )


@router.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse(request, "about.html", {"page_title": "О нас"})


# --- SEO ---


@router.get("/robots.txt", response_class=PlainTextResponse)
async def robots():
    base = get_settings().site_base_url.rstrip("/")
    return f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n"


@router.get("/sitemap.xml")
async def sitemap():
    base = get_settings().site_base_url.rstrip("/")
    urls = [f"{base}/", f"{base}/courts", f"{base}/about"]
    async with session_scope() as session:
        # все активные корты для индексации
        courts = await search_courts(session, CourtFilters(), offset=0, limit=100000)
    urls += [f"{base}/courts/{c.id}" for c in courts]
    body = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{body}</urlset>"
    )
    return Response(content=xml, media_type="application/xml")
