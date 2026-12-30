from functools import lru_cache
from typing import Self
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.users.schemas import Email

DEFAULT_EMBEDDING_MODEL = "local:BAAI/bge-small-en-v1.5"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        extra="ignore", env_ignore_empty=True, hide_input_in_errors=True
    )

    database_url: str
    redis_url: str
    public_url: str
    smtp_host: str = Field(min_length=1)
    smtp_port: int = Field(ge=1, le=65535)
    smtp_username: str = ""
    smtp_password: str = ""
    mail_from: str
    owner_email: Email
    embedding_model: str = Field(default=DEFAULT_EMBEDDING_MODEL, pattern=r"^(local|openai):\S+$")
    embedding_api_key: str = ""
    embedding_base_url: str = Field(default="", pattern=r"^(https?://\S+)?$")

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

    @model_validator(mode="after")
    def check_smtp_sign_in(self) -> Self:
        if bool(self.smtp_username) != bool(self.smtp_password):
            raise ValueError("Set both SMTP_USERNAME and SMTP_PASSWORD, or neither")
        return self

    @model_validator(mode="after")
    def check_embedding_access(self) -> Self:
        has_access = self.embedding_api_key or self.embedding_base_url
        if self.embedding_model.startswith("openai:") and not has_access:
            raise ValueError("Set EMBEDDING_API_KEY, or EMBEDDING_BASE_URL for your own server")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings.model_validate({})
