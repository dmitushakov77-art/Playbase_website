"""Общий экземпляр Jinja2 + глобальные переменные для всех шаблонов."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.queries import (
    DISTRICT_LABEL,
    INDOOR_LABEL,
    SPORT_EMOJI,
    SPORT_LABEL,
    SURFACE_LABEL,
    price_text,
)

_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

# Глобальные переменные, доступные во всех шаблонах.
_s = get_settings()
templates.env.globals.update(
    settings=_s,
    yandex_maps_api_key=_s.yandex_maps_api_key,
    bot_url=_s.bot_url,
    concierge_url=_s.concierge_url,
    instagram_url=_s.instagram_url,
    site_base_url=_s.site_base_url,
    DISTRICT_LABEL=DISTRICT_LABEL,
    SPORT_LABEL=SPORT_LABEL,
    SPORT_EMOJI=SPORT_EMOJI,
    INDOOR_LABEL=INDOOR_LABEL,
    SURFACE_LABEL=SURFACE_LABEL,
    price_text=price_text,
    now_year=datetime.now(tz=UTC).year,
)
