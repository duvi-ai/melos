import logging
from email.message import EmailMessage

import aiosmtplib

from app.config import get_settings
from app.jobs.errors import Blocked, Outside

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 15.0
TLS_PORT = 465
STARTTLS_PORT = 587


async def send(*, to: str, subject: str, text: str, html: str) -> None:
    settings = get_settings()
    use_tls = settings.smtp_port == TLS_PORT
    needs_starttls = not use_tls and (
        settings.smtp_port == STARTTLS_PORT or bool(settings.smtp_password)
    )

    message = EmailMessage()
    message["From"] = settings.mail_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username or None,
            password=settings.smtp_password or None,
            use_tls=use_tls,
            start_tls=needs_starttls or None,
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
