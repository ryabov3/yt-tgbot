from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import CachedVideo


class VideoCacheRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, youtube_id: str) -> CachedVideo | None:
        stmt = select(CachedVideo).where(CachedVideo.youtube_id == youtube_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert(
        self,
        youtube_id: str,
        file_id: str,
        title: str,
        duration: int,
        width: int,
        height: int,
    ) -> None:
        clean_title = title[:512]
        stmt = mysql_insert(CachedVideo).values(
            youtube_id=youtube_id,
            file_id=file_id,
            title=clean_title,
            duration=duration,
            width=width,
            height=height,
        )
        stmt = stmt.on_duplicate_key_update(
            file_id=stmt.inserted.file_id,
            title=stmt.inserted.title,
            duration=stmt.inserted.duration,
            width=stmt.inserted.width,
            height=stmt.inserted.height,
        )
        await self._session.execute(stmt)
        await self._session.commit()
