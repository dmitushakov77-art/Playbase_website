"""Тесты HTML-страниц (§4) и SEO-роутов."""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_home(client):
    r = await client.get("/")
    assert r.status_code == 200
    assert "PlayBase" in r.text
    # статистика: 4 активных корта
    assert "Как это работает" in r.text


@pytest.mark.asyncio
async def test_catalog_lists_courts(client):
    r = await client.get("/courts")
    assert r.status_code == 200
    assert "Tennis West Indoor" in r.text
    assert "Каталог" in r.text
    # форма фильтров присутствует
    assert 'name="sport"' in r.text and 'name="district"' in r.text


@pytest.mark.asyncio
async def test_catalog_filter_in_html(client):
    r = await client.get("/courts", params={"sport": "padel"})
    assert "Padel East" in r.text
    assert "Tennis West Indoor" not in r.text


@pytest.mark.asyncio
async def test_court_page_and_404(client):
    r = await client.get("/courts/1")
    assert r.status_code == 200
    assert "Tennis West Indoor" in r.text
    assert "Забронировать" in r.text  # website есть
    r404 = await client.get("/courts/999")
    assert r404.status_code == 404
    assert "не найден" in r404.text.lower()


@pytest.mark.asyncio
async def test_about(client):
    r = await client.get("/about")
    assert r.status_code == 200
    assert "О PlayBase" in r.text


@pytest.mark.asyncio
async def test_sitemap_and_robots(client):
    r = await client.get("/sitemap.xml")
    assert r.status_code == 200
    assert "/courts/1" in r.text
    assert r.headers["content-type"].startswith("application/xml")
    rb = await client.get("/robots.txt")
    assert rb.status_code == 200
    assert "Sitemap:" in rb.text
