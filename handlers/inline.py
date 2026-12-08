import html
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    CallbackQuery,
    ChosenInlineResult,
    FSInputFile,
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultCachedVideo,
    InlineQueryResultPhoto,
    InputMediaVideo,
    InputTextMessageContent,
)

from config.settings import Settings
from database.redis_cache import RedisVideoCache
from database.repository import VideoCacheRepository
from filters.youtube import YouTubeUrlFilter
from keyboards.inline import get_loading_keyboard
from services.youtube import (
    VideoTooLargeError,
    VideoTooLongError,
    YouTubeDownloader,
)

logger = logging.getLogger(__name__)
router = Router(name="inline")


@router.inline_query(YouTubeUrlFilter())
async def handle_inline_youtube_query(
    inline_query: InlineQuery,
    video_id: str,
    lexicon: dict[str, str],
    video_repo: VideoCacheRepository,
    redis_cache: RedisVideoCache,
) -> None:
    """Отвечает мгновенно: сначала проверяет Redis, затем MySQL, иначе отдаёт заглушку."""
    cached = await redis_cache.get(video_id)
    if not cached:
        db_cached = await video_repo.get(video_id)
        if db_cached:
            cached = {
                "file_id": db_cached.file_id,
                "title": db_cached.title,
                "duration": db_cached.duration,
                "width": db_cached.width,
                "height": db_cached.height,
            }
            await redis_cache.set(video_id, cached)

    if cached and cached.get("file_id"):
        title = str(cached.get("title") or lexicon["inline_cached_title"])
        result = InlineQueryResultCachedVideo(
            id=f"cached:{video_id}",
            video_file_id=str(cached["file_id"]),
            title=title[:128],
            description=lexicon["inline_cached_description"],
            caption=lexicon["video_caption"].format(title=html.escape(title))[:1024],
        )
        await inline_query.answer([result], cache_time=60, is_personal=False)
        return

    # Если видео ещё не в кэше — отдаём карточку-заглушку с превью YouTube
    # и обязательной inline-кнопкой (иначе Telegram не пришлёт inline_message_id)
    thumb_url = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
    placeholder = InlineQueryResultPhoto(
        id=f"download:{video_id}",
        photo_url=thumb_url,
        thumbnail_url=thumb_url,
        title=lexicon["inline_download_title"],
        description=lexicon["inline_download_description"],
        caption=lexicon["loading_caption"],
        reply_markup=get_loading_keyboard(lexicon),
    )
    await inline_query.answer([placeholder], cache_time=0, is_personal=True)


@router.inline_query()
async def handle_inline_fallback(
    inline_query: InlineQuery,
    bot: Bot,
    lexicon: dict[str, str],
) -> None:
    """Подсказка, если пользователь ещё не вставил ссылку или ссылка не от YouTube."""
    me = await bot.get_me()
    bot_username = me.username or "bot"
    query = inline_query.query.strip()

    if not query:
        title = lexicon["inline_empty_title"]
        description = lexicon["inline_empty_description"].format(bot_username=bot_username)
        message_text = lexicon["inline_empty_message"].format(bot_username=bot_username)
    else:
        title = lexicon["inline_invalid_title"]
        description = lexicon["inline_invalid_description"]
        message_text = lexicon["inline_invalid_message"]

    hint = InlineQueryResultArticle(
        id="hint",
        title=title,
        description=description,
        input_message_content=InputTextMessageContent(message_text=message_text),
    )
    await inline_query.answer([hint], cache_time=5, is_personal=True)


@router.chosen_inline_result()
async def handle_chosen_inline_result(
    chosen_result: ChosenInlineResult,
    bot: Bot,
    settings: Settings,
    lexicon: dict[str, str],
    downloader: YouTubeDownloader,
    video_repo: VideoCacheRepository,
    redis_cache: RedisVideoCache,
) -> None:
    """Скачивает видео в фоне, кэширует в MySQL + Redis и подменяет заглушку на видео."""
    result_id = chosen_result.result_id
    if not result_id.startswith("download:"):
        return

    inline_message_id = chosen_result.inline_message_id
    if not inline_message_id:
        logger.warning(
            "inline_message_id is missing for result %s. "
            "Enable /setinlinefeedback (100%%) in @BotFather and keep reply_markup on placeholder.",
            result_id,
        )
        return

    video_id = result_id.split(":", maxsplit=1)[1]
    downloaded = None
    try:
        downloaded = await downloader.download(video_id)
        caption = lexicon["video_caption"].format(title=html.escape(downloaded.title))[:1024]

        if settings.storage_chat_id:
            uploaded = await bot.send_video(
                chat_id=settings.storage_chat_id,
                video=FSInputFile(downloaded.video_path),
                thumbnail=(
                    FSInputFile(downloaded.thumbnail_path) if downloaded.thumbnail_path else None
                ),
                duration=downloaded.duration or None,
                width=downloaded.width or None,
                height=downloaded.height or None,
                supports_streaming=True,
                disable_notification=True,
            )
            if not uploaded.video:
                raise RuntimeError("Telegram did not return video metadata from storage upload")

            file_id = uploaded.video.file_id
            await video_repo.upsert(
                youtube_id=video_id,
                file_id=file_id,
                title=downloaded.title,
                duration=downloaded.duration,
                width=downloaded.width,
                height=downloaded.height,
            )
            await redis_cache.set(
                video_id,
                {
                    "file_id": file_id,
                    "title": downloaded.title,
                    "duration": downloaded.duration,
                    "width": downloaded.width,
                    "height": downloaded.height,
                },
            )
            media = InputMediaVideo(
                media=file_id,
                caption=caption,
                duration=downloaded.duration or None,
                width=downloaded.width or None,
                height=downloaded.height or None,
                supports_streaming=True,
            )
        else:
            media = InputMediaVideo(
                media=FSInputFile(downloaded.video_path),
                thumbnail=(
                    FSInputFile(downloaded.thumbnail_path) if downloaded.thumbnail_path else None
                ),
                caption=caption,
                duration=downloaded.duration or None,
                width=downloaded.width or None,
                height=downloaded.height or None,
                supports_streaming=True,
            )

        await bot.edit_message_media(
            inline_message_id=inline_message_id,
            media=media,
            reply_markup=None,
        )
    except VideoTooLongError as exc:
        await _safe_edit_caption(
            bot,
            inline_message_id,
            lexicon["error_too_long"].format(
                duration=exc.duration,
                max_duration=settings.max_duration_seconds,
            ),
        )
    except VideoTooLargeError:
        await _safe_edit_caption(
            bot,
            inline_message_id,
            lexicon["error_too_large"].format(max_size=settings.max_file_size_mb),
        )
    except Exception:
        logger.exception("Failed to process inline video %s", video_id)
        await _safe_edit_caption(bot, inline_message_id, lexicon["error_download_failed"])
    finally:
        if downloaded:
            downloaded.cleanup()


@router.callback_query(F.data == "noop")
async def handle_loading_button_tap(
    callback: CallbackQuery,
    lexicon: dict[str, str],
) -> None:
    await callback.answer(lexicon["still_downloading"], show_alert=False)


async def _safe_edit_caption(bot: Bot, inline_message_id: str, caption: str) -> None:
    try:
        await bot.edit_message_caption(
            inline_message_id=inline_message_id,
            caption=caption,
            reply_markup=None,
        )
    except TelegramBadRequest as exc:
        logger.warning("Could not edit inline error caption: %s", exc)
