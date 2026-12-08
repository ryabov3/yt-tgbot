import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis

from config.settings import settings
from database.engine import create_engine_from_url, create_session_factory
from database.redis_cache import RedisVideoCache
from handlers import get_main_router
from lexicon import LEXICON_RU
from middlewares.db import DbSessionMiddleware
from services.youtube import YouTubeDownloader


async def main() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    logger = logging.getLogger(__name__)

    session = None
    if settings.bot_api_server_url:
        session = AiohttpSession(
            api=TelegramAPIServer.from_base(settings.bot_api_server_url)
        )

    bot = Bot(
        token=settings.bot_token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    redis_client: Redis | None = None
    storage = MemoryStorage()
    if settings.redis_url:
        try:
            redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
            await redis_client.ping()
            storage = RedisStorage(redis=redis_client)
            logger.info("Connected to Redis: %s", settings.redis_url)
        except Exception as exc:
            logger.warning("Redis unavailable (%s), using MemoryStorage", exc)
            redis_client = None

    engine = create_engine_from_url(settings.async_database_url)
    session_factory = create_session_factory(engine)

    downloader = YouTubeDownloader(
        temp_dir=settings.temp_dir,
        max_duration_seconds=settings.max_duration_seconds,
        max_file_size_mb=settings.max_file_size_mb,
        proxy=settings.youtube_proxy,
        cookies_path=settings.youtube_cookies_path,
        concurrency=settings.download_concurrency,
    )

    dp = Dispatcher(storage=storage)

    # Загружаем словарь фраз и зависимости во внутренний словарь диспетчера aiogram
    dp["lexicon"] = LEXICON_RU
    dp["settings"] = settings
    dp["downloader"] = downloader
    dp["redis_cache"] = RedisVideoCache(
        redis_client,
        ttl_seconds=settings.redis_cache_ttl_seconds,
    )

    dp.update.middleware(DbSessionMiddleware(session_factory))
    dp.include_router(get_main_router())

    logger.info("Starting YouTube Inline Bot...")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(
            bot,
            allowed_updates=[
                "message",
                "inline_query",
                "chosen_inline_result",
                "callback_query",
            ],
        )
    finally:
        await bot.session.close()
        await engine.dispose()
        if redis_client:
            await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
