FROM python:3.12-slim

# Устанавливаем ffmpeg (для сборки MP4 H.264/AAC с faststart) и сертификаты
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем uv из официального образа
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

# Сначала устанавливаем зависимости (кэшируется слоем Docker)
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-install-project --no-dev

# Копируем исходный код проекта
COPY . .

RUN mkdir -p /app/data /tmp/yt_inline_bot

# Применяем миграции Alembic к MySQL и запускаем бота
CMD ["sh", "-c", "uv run alembic upgrade head && uv run python main.py"]
