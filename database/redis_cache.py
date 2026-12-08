import json
import logging

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class RedisVideoCache:
    def __init__(self, redis: Redis | None, ttl_seconds: int = 604800) -> None:
        self._redis = redis
        self._ttl = ttl_seconds

    @staticmethod
    def _key(youtube_id: str) -> str:
        return f"yt_video:{youtube_id}"

    async def get(self, youtube_id: str) -> dict[str, object] | None:
        if not self._redis:
            return None
        try:
            raw = await self._redis.get(self._key(youtube_id))
            return json.loads(raw) if raw else None
        except Exception as exc:
            logger.warning("Redis read failed: %s", exc)
            return None

    async def set(self, youtube_id: str, payload: dict[str, object]) -> None:
        if not self._redis:
            return
        try:
            await self._redis.set(
                self._key(youtube_id),
                json.dumps(payload, ensure_ascii=False),
                ex=self._ttl,
            )
        except Exception as exc:
            logger.warning("Redis write failed: %s", exc)
