import logging
from email.message import EmailMessage
from urllib.parse import unquote, urlparse

import aiosmtplib

from app.config import get_settings
from app.jobs.errors import Blocked, Outside

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 15.0


def _smtp_config() -> tuple[str, int, str | None, str | None, bool, bool]:
    parsed = urlparse(get_settings().smtp_url)
    host = parsed.hostname
    if not host:
        raise Blocked("SMTP_URL is missing a host")
    use_tls = parsed.scheme == "smtps"
    default_port = 465 if use_tls else 587
    port = parsed.port or default_port
    username = unquote(parsed.username) if parsed.username is not None else None
    password = unquote(parsed.password) if parsed.password is not None else None
    start_tls = not use_tls and (password is not None or port == 587)
    return host, port, username, password, use_tls, start_tls


async def send(*, to: str, subject: str, text: str, html: str) -> None:
    settings = get_settings()
    host, port, username, password, use_tls, start_tls = _smtp_config()

    message = EmailMessage()
    message["From"] = settings.mail_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    try:
        await aiosmtplib.send(
            message,
            hostname=host,
            port=port,
            username=username,
            password=password,
            use_tls=use_tls,
            start_tls=start_tls,
            timeout=SMTP_TIMEOUT_SECONDS,
        )
    except aiosmtplib.SMTPAuthenticationError as exc:
        logger.error("mail authentication failed")
        raise Blocked("Mail server refused the credentials") from exc
    except aiosmtplib.SMTPException as exc:
        logger.warning("mail send failed error_type=%s", type(exc).__name__)
        raise Outside(f"Mail server error: {type(exc).__name__}") from exc
    except OSError as exc:
        logger.warning("mail connection failed error_type=%s", type(exc).__name__)
        raise Outside(f"Mail connection failed: {type(exc).__name__}") from exc
