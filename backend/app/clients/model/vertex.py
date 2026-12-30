from functools import lru_cache

import google.auth
from google.auth.exceptions import GoogleAuthError, TransportError
from langchain_core.exceptions import ModelAuthenticationError, ModelPermissionDeniedError
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from app.clients.model import google as gemini
from app.clients.model.errors import NO_ANSWER
from app.clients.model.types import LIMITS, Purpose
from app.jobs.errors import Blocked, Outside

SCOPE = "https://www.googleapis.com/auth/cloud-platform"
LOCATION = "global"
NO_IDENTITY = (
    "This server has no Google Cloud identity. Run it on Google Cloud with a service account, "
    "or set up Application Default Credentials"
)
NO_PROJECT = "This server's Google Cloud identity has no project. Use a service account"
NOT_ALLOWED = (
    "Google Cloud refused. Turn on the Vertex AI API, give this server's service account the role "
    "Vertex AI User, and check that the project may use the model in MODEL"
)


@lru_cache
def connect(name: str, purpose: Purpose) -> BaseChatModel:
    credentials, project = google.auth.default(scopes=[SCOPE])
    if not project:
        raise Blocked(NO_PROJECT)
    limits = LIMITS[purpose]
    model = ChatGoogleGenerativeAI(
        model=name,
        credentials=credentials,
        project=project,
        location=LOCATION,
        max_tokens=limits.output_tokens,
        max_retries=0,
    )
    gemini.set_thinking(model, limits)
    return model


def read_error(error: Exception) -> Exception | None:
    if isinstance(error, TransportError):
        return Outside(NO_ANSWER)
    if isinstance(error, GoogleAuthError):
        return Blocked(NO_IDENTITY)
    if isinstance(error, ModelAuthenticationError | ModelPermissionDeniedError):
        return Blocked(NOT_ALLOWED)
    return gemini.read_error(error)
