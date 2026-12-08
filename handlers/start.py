import html
import logging

from aiogram import Bot, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import FSInputFile, Message

from config.settings import Settings
from database.redis_cache import RedisVideoCache
from database.repository import VideoCacheRepository
from filters.youtube import YouTubeUrlFilter
from keyboards.inline import get_start_keyboard
from services.youtube import (
    VideoTooLargeError,
    VideoTooLongError,
    YouTubeDownloader,
)

logger = logging.getLogger(__name__)
router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    bot: Bot,
    lexicon: dict[str, str],
) -> None:
    me = await bot.get_me()
    text = lexicon["start_message"].format(bot_username=me.username or "bot")
    await message.answer(
        text=text,
        reply_markup=get_start_keyboard(lexicon),
    )


@router.message(Command("help"))
async def cmd_help(
    message: Message,
    settings: Settings,
    lexicon: dict[str, str],
) -> None:
    text = lexicon["help_message"].format(
        max_duration=settings.max_duration_seconds,
        max_size=settings.max_file_size_mb,
    )
    await message.answer(text=text)


@router.message(YouTubeUrlFilter())
async def handle_direct_youtube_link(
    message: Message,
    video_id: str,
    settings: Settings,
    lexicon: dict[str, str],
    downloader: YouTubeDownloader,
    video_repo: VideoCacheRepository,
    redis_cache: RedisVideoCache,
) -> None:
    """Поддержка прямой отправки ссылки в личку боту."""
    cached = await redis_cache.get(video_id)
    if cached and cached.get("file_id"):
        await message.answer_video(
            video=str(cached["file_id"]),
            caption=html.escape(str(cached.get("title") or ""))[:1024],
            supports_streaming=True,
        )
        return

    db_cached = await video_repo.get(video_id)
    if db_cached:
        await redis_cache.set(
            video_id,
            {
                "file_id": db_cached.file_id,
                "title": db_cached.title,
                "duration": db_cached.duration,
                "width": db_cached.width,
                "height": db_cached.height,
            },
        )
        await message.answer_video(
            video=db_cached.file_id,
            caption=html.escape(db_cached.title)[:1024],
            supports_streaming=True,
        )
        return

    status_msg = await message.answer(lexicon["dm_downloading"])
    downloaded = None
    try:
        downloaded = await downloader.download(video_id)
        caption = lexicon["video_caption"].format(title=html.escape(downloaded.title))[:1024]
        sent = await message.answer_video(
            video=FSInputFile(downloaded.video_path),
            thumbnail=FSInputFile(downloaded.thumbnail_path) if downloaded.thumbnail_path else None,
            caption=caption,
            duration=downloaded.duration or None,
            width=downloaded.width or None,
            height=downloaded.height or None,
            supports_streaming=True,
        )
        if sent.video:
            await video_repo.upsert(
                youtube_id=video_id,
                file_id=sent.video.file_id,
                title=downloaded.title,
                duration=downloaded.duration,
                width=downloaded.width,
                height=downloaded.height,
            )
            await redis_cache.set(
                video_id,
                {
                    "file_id": sent.video.file_id,
                    "title": downloaded.title,
                    "duration": downloaded.duration,
                    "width": downloaded.width,
                    "height": downloaded.height,
                },
            )
        await status_msg.delete()
    except VideoTooLongError as exc:
        await status_msg.edit_text(
            lexicon["error_too_long"].format(
                duration=exc.duration,
                max_duration=settings.max_duration_seconds,
            )
        )
    except VideoTooLargeError:
        await status_msg.edit_text(
            lexicon["error_too_large"].format(max_size=settings.max_file_size_mb)
        )
    except Exception:
        logger.exception("Failed to download video %s in DM", video_id)
        await status_msg.edit_text(lexicon["error_download_failed"])
    finally:
        if downloaded:
            downloaded.cleanup()
