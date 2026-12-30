import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def _error(request: Request, status: int, code: str, message: str) -> JSONResponse:
    rid = request.state.rid
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message, "rid": rid}},
        headers={"x-request-id": rid},
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError) -> JSONResponse:
        return _error(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0]
        field = ".".join(str(part) for part in first["loc"][1:])
        if first["type"] == "value_error":
            message = str(first["ctx"]["error"])
        else:
            message = f"{field}: {first['msg']}" if field else str(first["msg"])
        return _error(request, 422, "VALIDATION_FAILED", message)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return _error(request, exc.status_code, "HTTP_ERROR", exc.detail)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Request %s failed", request.state.rid, exc_info=exc)
        return _error(request, 500, "INTERNAL", "Something went wrong on the server")
