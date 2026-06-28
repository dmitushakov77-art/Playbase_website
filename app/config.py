"""Настройки сайта. Читает переменные окружения и .env.

Сайт read-only по той же PostgreSQL-базе, что и бот (таблица ``courts``).
Своих миграций не имеет — схему владеет бот.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # DSN PostgreSQL (asyncpg) — та же база, что у бота.
    # Для локального запуска/тестов можно sqlite+aiosqlite.
    database_url: str = Field(
        default="postgresql+asyncpg://playbase:playbase@postgres:5432/playbase",
        alias="DATABASE_URL",
    )

    # Ключ Яндекс.Карт JS API (§6 ТЗ-2). Пусто — карта покажет заглушку.
    yandex_maps_api_key: str = Field(default="", alias="YANDEX_MAPS_API_KEY")

    # Ссылка на Telegram-бота (кнопка «Открыть бот»).
    bot_url: str = Field(default="https://t.me/PlayBaseBot", alias="BOT_URL")
    # Ссылка на чат консьержа (та же, что в боте).
    concierge_url: str = Field(default="https://t.me/PlayBaseConcierge", alias="CONCIERGE_URL")

    # Контакты для футера.
    instagram_url: str = Field(default="", alias="INSTAGRAM_URL")
    # Канонический базовый URL сайта (для sitemap/SEO).
    site_base_url: str = Field(default="https://playbase.ru", alias="SITE_BASE_URL")

    # Сколько карточек на страницу каталога (пагинация «Показать ещё 20»).
    page_size: int = Field(default=20, alias="PAGE_SIZE")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
