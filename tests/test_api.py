"""Тесты JSON API (§6)."""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_list_all_active(client):
    r = await client.get("/api/courts")
    assert r.status_code == 200
    data = r.json()
    # активных кортов 4 (id=5 неактивен)
    assert data["total"] == 4
    assert {c["id"] for c in data["items"]} == {1, 2, 3, 4}


@pytest.mark.asyncio
async def test_filter_sport_tennis(client):
    r = await client.get("/api/courts", params={"sport": "tennis"})
    ids = {c["id"] for c in r.json()["items"]}
    # tennis матчит tennis + both → 1, 2, 4
    assert ids == {1, 2, 4}


@pytest.mark.asyncio
async def test_filter_district_and_metro(client):
    r = await client.get("/api/courts", params={"district": "west"})
    assert {c["id"] for c in r.json()["items"]} == {1, 2}
    # Подстрока станции. Регистр совпадает с данными: SQLite (тесты) не сворачивает
    # регистр кириллицы в LIKE; в проде Postgres ILIKE регистронезависим.
    r = await client.get("/api/courts", params={"metro": "Крыл"})
    assert {c["id"] for c in r.json()["items"]} == {1, 2}


@pytest.mark.asyncio
async def test_filter_price_max(client):
    r = await client.get("/api/courts", params={"price_max": 1500})
    # price_from <= 1500 → id 1 (1500), 2 (1000)
    assert {c["id"] for c in r.json()["items"]} == {1, 2}


@pytest.mark.asyncio
async def test_filter_indoor(client):
    r = await client.get("/api/courts", params={"indoor": "outdoor"})
    # outdoor + both → 2, 4
    assert {c["id"] for c in r.json()["items"]} == {2, 4}


@pytest.mark.asyncio
async def test_pagination(client):
    r = await client.get("/api/courts", params={"limit": 2, "offset": 0})
    d = r.json()
    assert len(d["items"]) == 2
    assert d["has_more"] is True
    r2 = await client.get("/api/courts", params={"limit": 2, "offset": 2})
    assert r2.json()["has_more"] is False


@pytest.mark.asyncio
async def test_map_only_with_coords(client):
    r = await client.get("/api/courts/map")
    ids = {c["id"] for c in r.json()["items"]}
    # координаты есть у 1, 2, 4 (3 без lat/lon)
    assert ids == {1, 2, 4}


@pytest.mark.asyncio
async def test_court_detail_and_404(client):
    r = await client.get("/api/courts/4")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "Both Center"
    assert body["has_schedule"] is True
    assert (await client.get("/api/courts/999")).status_code == 404
    # неактивный корт недоступен
    assert (await client.get("/api/courts/5")).status_code == 404
