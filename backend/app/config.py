from functools import lru_cache
from urllib.parse import urlparse

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOOPBACK = {"localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str
    redis_url: str
    public_url: str
    smtp_url: str
    mail_from: str

    @field_validator("redis_url")
    @classmethod
    def check_redis_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            raise ValueError("REDIS_URL must be a redis or rediss address")
        return value

    @field_validator("public_url")
    @classmethod
    def check_public_url(cls, value: str) -> str:
        cleaned = value.rstrip("/")
        parsed = urlparse(cleaned)
        if not parsed.netloc or not (
            parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in LOOPBACK)
        ):
            raise ValueError("PUBLIC_URL must be an https address, or http on localhost")
        return cleaned

    @property
    def mcp_url(self) -> str:
        return f"{self.public_url}/mcp"

    @field_validator("smtp_url")
    @classmethod
    def check_smtp_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"smtp", "smtps"} or not parsed.hostname:
            raise ValueError("SMTP_URL must be an smtp or smtps address")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings.model_validate({})
