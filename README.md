# PlayBase — публичный сайт (ТЗ-2)

Веб-каталог теннисных и падел-кортов Москвы: фильтры, карта, страницы кортов,
консьерж. **Отдельный проект**, но читает **ту же PostgreSQL-базу, что и бот**
(таблица `courts`, read-only) — единый источник данных.

## Стек

- Python 3.12, **FastAPI** + **Jinja2** (SSR — хорошо для SEO)
- SQLAlchemy 2 async + asyncpg (та же БД, что у бота)
- **Tailwind** (CDN) + ванильный JS
- Карта — **Яндекс.Карты JS API** (ключ в `.env`)
- pytest для тестов (на SQLite, без боевой БД)

> Стек выбран под существующую инфраструктуру: переиспользуем схему БД и стиль
> деплоя бота, не плодим вторую кодовую базу/драйвер. ТЗ-2 §6 допускает выбор
> стека разработчиком.

## Страницы (§4)

| URL | Что |
| --- | --- |
| `/` | Главная: hero, как работает, статистика, консьерж |
| `/courts` | Каталог: фильтры (вид спорта, округ, метро, бюджет, тип) + список + карта |
| `/courts/{id}` | Страница корта: инфо, карта, кнопки звонок/бронь/консьерж |
| `/about` | О проекте |
| `/sitemap.xml`, `/robots.txt` | SEO |

Фильтры отражаются в URL (`/courts?sport=tennis&district=west`) — для шеринга и SEO.

## JSON API (§6)

```
GET /api/courts?sport=&district=&metro=&price_max=&indoor=&offset=&limit=
GET /api/courts/map?...        # только корты с координатами (пины)
GET /api/courts/{id}
```

## Запуск (Docker)

```bash
cp .env.example .env
# заполнить: DATABASE_URL (на Postgres бота), YANDEX_MAPS_API_KEY, BOT_URL, CONCIERGE_URL
docker compose up -d --build
# открыть http://localhost:8000
```

Сайт ничего не пишет в БД — нужен только доступ на чтение к таблице `courts`,
которую наполняет бот. Если БД бота в другой docker-сети — подключи её в
`docker-compose.yml` (см. комментарии) или укажи внешний `DATABASE_URL`.

## Локальная разработка

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

### Быстрое превью на SQLite (без Postgres и ключа карты)

```bash
# PowerShell:  $env:DATABASE_URL="sqlite+aiosqlite:///./dev.sqlite"
export DATABASE_URL="sqlite+aiosqlite:///./dev.sqlite"
python seed_demo.py                 # 6 демо-кортов
uvicorn app.main:app --port 8000
# открыть http://localhost:8000  (каталог: http://localhost:8000/courts)
```

## Переменные окружения

| Переменная | Описание |
| --- | --- |
| `DATABASE_URL` | DSN PostgreSQL (asyncpg) — та же база, что у бота. |
| `YANDEX_MAPS_API_KEY` | Ключ Яндекс.Карт JS API. Пусто — карта показывает заглушку. |
| `BOT_URL` | Ссылка на Telegram-бота (кнопка «Открыть бот»). |
| `CONCIERGE_URL` | Ссылка на чат консьержа. |
| `INSTAGRAM_URL` | Ссылка Instagram (футер). Опционально. |
| `SITE_BASE_URL` | Канонический адрес сайта (sitemap/canonical). |
| `PAGE_SIZE` | Карточек на страницу каталога (по умолчанию 20). |

## Тесты

```bash
pytest        # на SQLite, боевая БД не нужна
```

## Что дальше

- Фото кортов (в БД пока нет поля photo — карточки используют брендовый фон).
- Онлайн-бронь/слоты на сайте (Фаза 2, как в боте §6b) — когда будет боевой API.
- Lighthouse-оптимизация (сейчас Tailwind через CDN; для прод-полировки — сборка Tailwind).
