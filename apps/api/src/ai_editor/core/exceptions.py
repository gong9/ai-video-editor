"""Custom exceptions."""

from typing import Any


class AppException(Exception):
    """Base application exception."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(AppException):
    """Resource not found."""


class ValidationError(AppException):
    """Validation error."""


class ProcessingError(AppException):
    """Processing error."""


class ExternalServiceError(AppException):
    """External service error."""

