import logging
from typing import TYPE_CHECKING

import sentry_sdk
from sentry_sdk.integrations.atexit import AtexitIntegration
from sentry_sdk.integrations.dedupe import DedupeIntegration
from sentry_sdk.integrations.excepthook import ExcepthookIntegration
from sentry_sdk.integrations.logging import LoggingIntegration

from app.config import get_settings

if TYPE_CHECKING:
    from sentry_sdk.types import Event, Hint

OWN_LOGGERS = "app."


def _without_private_text(event: "Event", _: "Hint") -> "Event":
    for exception in event.get("exception", {}).get("values", []):
        exception.pop("value", None)
    logger = event.get("logger") or ""
    if "logentry" in event and not logger.startswith(OWN_LOGGERS):
        event["logentry"] = {"message": logger}
    event.pop("extra", None)
    return event


def start(process: str) -> None:
    settings = get_settings()
    if not settings.sentry_backend_dsn:
        return
    sentry_sdk.init(
        dsn=settings.sentry_backend_dsn,
        release=settings.release,
        environment=settings.environment,
        server_name=process,
        default_integrations=False,
        auto_enabling_integrations=False,
        integrations=[
            LoggingIntegration(level=None, event_level=logging.ERROR, breadcrumb_level=None),
            ExcepthookIntegration(),
            DedupeIntegration(),
            AtexitIntegration(),
        ],
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_headers": {"request": {"mode": "off"}},
            "http_bodies": [],
            "url_query_params": {"mode": "off"},
            "graphql": {"document": False, "variables": False},
            "gen_ai": {"inputs": False, "outputs": False},
            "mcp": {"inputs": False, "outputs": False},
            "database_query_data": False,
            "queues": False,
            "stack_frame_variables": False,
        },
        max_breadcrumbs=0,
        auto_session_tracking=False,
        send_client_reports=False,
        trace_propagation_targets=[],
        before_send=_without_private_text,
    )
