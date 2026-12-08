import re

from aiogram.filters import BaseFilter
from aiogram.types import InlineQuery, Message

YOUTUBE_ID_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.|m\.)?"
    r"(?:youtube\.com/(?:shorts/|watch\?(?:[^\s&]+&)*v=|embed/|v/)|youtu\.be/)"
    r"([A-Za-z0-9_-]{11})"
)


def extract_youtube_video_id(text: str | None) -> str | None:
    if not text:
        return None
    match = YOUTUBE_ID_PATTERN.search(text.strip())
    return match.group(1) if match else None


class YouTubeUrlFilter(BaseFilter):
    async def __call__(self, event: InlineQuery | Message) -> bool | dict[str, str]:
        raw_text = event.query if isinstance(event, InlineQuery) else event.text
        video_id = extract_youtube_video_id(raw_text)
        if not video_id:
            return False
        return {"video_id": video_id}
