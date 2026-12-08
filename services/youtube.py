import asyncio
import logging
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yt_dlp

logger = logging.getLogger(__name__)


class YouTubeDownloadError(Exception):
    pass


class VideoTooLongError(YouTubeDownloadError):
    def __init__(self, duration: int) -> None:
        self.duration = duration
        super().__init__(f"Video duration {duration}s exceeds limit")


class VideoTooLargeError(YouTubeDownloadError):
    def __init__(self, size_bytes: int) -> None:
        self.size_bytes = size_bytes
        super().__init__(f"Video size {size_bytes} bytes exceeds limit")


@dataclass(slots=True)
class DownloadedVideo:
    youtube_id: str
    video_path: Path
    thumbnail_path: Path | None
    work_dir: Path
    title: str
    duration: int
    width: int
    height: int

    def cleanup(self) -> None:
        shutil.rmtree(self.work_dir, ignore_errors=True)


class YouTubeDownloader:
    def __init__(
        self,
        temp_dir: Path,
        max_duration_seconds: int = 180,
        max_file_size_mb: int = 48,
        proxy: str | None = None,
        cookies_path: str | None = None,
        concurrency: int = 3,
    ) -> None:
        self._temp_dir = temp_dir
        self._temp_dir.mkdir(parents=True, exist_ok=True)
        self._max_duration = max_duration_seconds
        self._max_size_bytes = max_file_size_mb * 1024 * 1024
        self._proxy = proxy
        self._cookies_path = cookies_path
        self._semaphore = asyncio.Semaphore(concurrency)

    def _base_opts(self) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "socket_timeout": 20,
            "retries": 2,
        }
        if self._proxy:
            opts["proxy"] = self._proxy
        if self._cookies_path and Path(self._cookies_path).is_file():
            opts["cookiefile"] = self._cookies_path
        return opts

    def _download_sync(self, video_id: str) -> DownloadedVideo:
        url = f"https://www.youtube.com/watch?v={video_id}"
        work_dir = Path(tempfile.mkdtemp(prefix=f"yt_{video_id}_", dir=self._temp_dir))

        try:
            # 1. Проверяем метаданные до скачивания
            with yt_dlp.YoutubeDL(self._base_opts()) as ydl:
                info = ydl.extract_info(url, download=False)
                if not info:
                    raise YouTubeDownloadError("Empty video info")

            duration = int(info.get("duration") or 0)
            if duration > self._max_duration:
                raise VideoTooLongError(duration)

            # 2. Скачиваем в MP4 (H.264 + AAC) с faststart для нативного плеера Telegram
            output_template = str(work_dir / "%(id)s.%(ext)s")
            download_opts = {
                **self._base_opts(),
                "outtmpl": output_template,
                "format": (
                    "bestvideo[vcodec^=avc1][ext=mp4][height<=1080]+bestaudio[ext=m4a]/"
                    "best[vcodec^=avc1][ext=mp4][height<=1080]/"
                    "best[ext=mp4]/best"
                ),
                "merge_output_format": "mp4",
                "writethumbnail": True,
                "postprocessors": [
                    {
                        "key": "FFmpegVideoConvertor",
                        "preferedformat": "mp4",
                    },
                    {
                        "key": "FFmpegThumbnailsConvertor",
                        "format": "jpg",
                    },
                ],
                "postprocessor_args": {
                    "merger": ["-movflags", "+faststart"],
                    "videoconvertor": [
                        "-c:v",
                        "libx264",
                        "-preset",
                        "veryfast",
                        "-c:a",
                        "aac",
                        "-movflags",
                        "+faststart",
                    ],
                },
            }

            with yt_dlp.YoutubeDL(download_opts) as ydl:
                final_info = ydl.extract_info(url, download=True)

            video_files = sorted(work_dir.glob("*.mp4"))
            if not video_files:
                raise YouTubeDownloadError("MP4 file not produced")

            video_path = video_files[0]
            file_size = video_path.stat().st_size
            if file_size > self._max_size_bytes:
                raise VideoTooLargeError(file_size)

            thumb_files = sorted(work_dir.glob("*.jpg"))
            thumb_path = thumb_files[0] if thumb_files else None

            title = str(final_info.get("title") or info.get("title") or "YouTube Video")
            width = int(final_info.get("width") or info.get("width") or 0)
            height = int(final_info.get("height") or info.get("height") or 0)
            final_duration = int(final_info.get("duration") or duration)

            return DownloadedVideo(
                youtube_id=video_id,
                video_path=video_path,
                thumbnail_path=thumb_path,
                work_dir=work_dir,
                title=title,
                duration=final_duration,
                width=width,
                height=height,
            )
        except Exception:
            shutil.rmtree(work_dir, ignore_errors=True)
            raise

    async def download(self, video_id: str) -> DownloadedVideo:
        async with self._semaphore:
            return await asyncio.to_thread(self._download_sync, video_id)
