"""Точка входа FastAPI-приложения сайта PlayBase (ТЗ-2)."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.db import dispose_engine
from app.routes import api, pages
from app.templating import templates

_STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=get_settings().log_level.upper())
    yield
    await dispose_engine()


app = FastAPI(title="PlayBase — корты Москвы", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")
app.include_router(pages.router)
app.include_router(api.router)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and not request.url.path.startswith("/api/"):
        return templates.TemplateResponse(
            request, "404.html", {"page_title": "Страница не найдена"}, status_code=404
        )
    # API и прочие коды — JSON.
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


@app.get("/healthz", response_class=HTMLResponse)
async def healthz():
    return "ok"
