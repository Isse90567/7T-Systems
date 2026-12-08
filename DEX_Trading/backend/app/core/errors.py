from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class ResourceNotFoundError(ApiError):
    def __init__(self, message: str = "Requested resource not found.") -> None:
        super().__init__(404, "RESOURCE_NOT_FOUND", message)


class ValidationError(ApiError):
    def __init__(self, message: str = "Invalid request data.") -> None:
        super().__init__(422, "VALIDATION_ERROR", message)


class ConflictError(ApiError):
    def __init__(self, message: str = "Conflicting request.") -> None:
        super().__init__(409, "CONFLICT", message)


class ForbiddenError(ApiError):
    def __init__(self, message: str = "Permission denied.") -> None:
        super().__init__(403, "PERMISSION_DENIED", message)


class UnauthorizedError(ApiError):
    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(401, "UNAUTHENTICATED", message)


class ServiceUnavailableError(ApiError):
    def __init__(self, message: str = "Trading service unavailable.") -> None:
        super().__init__(503, "SERVICE_UNAVAILABLE", message)


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": {"code": code, "message": message}},
    )


async def api_error_handler(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ApiError):
        raise exc
    return error_response(exc.status_code, exc.code, exc.message)


async def request_validation_handler(_: Request, exc: Any) -> JSONResponse:
    return error_response(422, "VALIDATION_ERROR", str(exc))
