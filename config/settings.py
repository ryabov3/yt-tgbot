from pathlib import Path
from urllib.parse import quote_plus

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: str
    storage_chat_id: int | None = None
    bot_api_server_url: str | None = None

    # Прокси и cookies для yt-dlp
    youtube_proxy: str | None = None
    youtube_cookies_path: str | None = None

    # Лимиты для коротких видео
    max_duration_seconds: int = 180
    max_file_size_mb: int = 48
    download_concurrency: int = 3

    # MySQL
    mysql_host: str = "mysql"
    mysql_port: int = 3306
    mysql_database: str = "yt_inline_bot"
    mysql_user: str = "bot_user"
    mysql_password: str = "change_me_bot_password"
    database_url: str | None = None

    # Redis
    redis_url: str | None = "redis://redis:6379/0"
    redis_cache_ttl_seconds: int = 604800

    temp_dir: Path = Path("/tmp/yt_inline_bot")
    log_level: str = "INFO"

    @field_validator(
        "storage_chat_id",
        "bot_api_server_url",
        "youtube_proxy",
        "youtube_cookies_path",
        "database_url",
        "redis_url",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def async_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        user = quote_plus(self.mysql_user)
        password = quote_plus(self.mysql_password)
        return (
            f"mysql+aiomysql://{user}:{password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )


settings = Settings()
