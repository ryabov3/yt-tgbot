# YouTube Inline Bot (aiogram 3 + MySQL + SQLAlchemy + Redis + uv + Docker)

Telegram-бот для скачивания коротких видео с YouTube (Shorts и обычные ролики) через инлайн-режим (`@бот ссылка`) в любом личном или групповом чате. Отправляет ролик как **проигрываемое видео** (MP4 H.264/AAC с `faststart` и `supports_streaming=True`), а не файлом.

## Стек и кэширование
- **aiogram 3** + `uv` + Docker Compose
- **MySQL 8.4 + SQLAlchemy 2.0 (`aiomysql`) + Alembic** — постоянное хранилище связок `youtube_id → telegram file_id`
- **Redis 7** — быстрый L1-кэш для мгновенного ответа в `inline_query` + `RedisStorage` для FSM

## 1. Настройка бота в @BotFather (обязательно!)

1. Создайте бота через `/newbot` и получите `BOT_TOKEN`.
2. Включите **Inline Mode**: `/setinline` → выберите бота → задайте подсказку, например `Вставьте ссылку на YouTube`.
3. Включите **Inline Feedback**: `/setinlinefeedback` → выберите бота → выберите **`100%`** (без этого Telegram не пришлёт `inline_message_id` для подмены заглушки на видео).
4. *(Рекомендуется для кэширования)* Создайте приватный Telegram-канал, добавьте туда бота администратором и запишите его ID (`-100...`) в `STORAGE_CHAT_ID`.

## 2. Настройка `.env` и прокси

```bash
cp .env.example .env
```

Заполните в `.env`:
- `BOT_TOKEN` — токен от `@BotFather`.
- `STORAGE_CHAT_ID` — ID вашего приватного канала-буфера (для получения `file_id` и кэширования в MySQL + Redis).
- **`YOUTUBE_PROXY`** — ваш прокси для `yt-dlp`:
  - `YOUTUBE_PROXY=http://login:password@ip:port`
  - `YOUTUBE_PROXY=socks5://login:password@ip:port`
- `MYSQL_PASSWORD` и `MYSQL_ROOT_PASSWORD` — пароли для MySQL.
- *(Опционально)* `YOUTUBE_COOKIES_PATH=/app/data/cookies.txt` — если YouTube требует cookies.

## 3. Запуск через Docker

```bash
docker compose up --build -d
```

При старте контейнер `bot` дождётся готовности `mysql` и `redis`, автоматически прогонит миграции (`uv run alembic upgrade head`) и запустит бота.

Проверить логи:

```bash
docker compose logs -f bot
```

## 4. Как менять тексты бота

Все фразы находятся в `lexicon/ru.py` (`LEXICON_RU`). На старте приложения словарь загружается во внутреннее хранилище диспетчера `dp["lexicon"] = LEXICON_RU` и передаётся в хендлеры автоматически.
