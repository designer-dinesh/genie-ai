"""
Custom exception hierarchy for the AI Platform.
Each exception maps to a specific HTTP status code.
"""
from __future__ import annotations


class AppError(Exception):
    """Base application exception."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str = "An unexpected error occurred") -> None:
        super().__init__(message)
        self.message = message

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(message={self.message!r})"


# ── HTTP 400 ──────────────────────────────────────────────────────────────────

class ValidationError(AppError):
    status_code = 400
    error_code = "VALIDATION_ERROR"


class BadRequestError(AppError):
    status_code = 400
    error_code = "BAD_REQUEST"


# ── HTTP 401 ──────────────────────────────────────────────────────────────────

class AuthenticationError(AppError):
    status_code = 401
    error_code = "AUTHENTICATION_FAILED"


# ── HTTP 403 ──────────────────────────────────────────────────────────────────

class PermissionDeniedError(AppError):
    status_code = 403
    error_code = "PERMISSION_DENIED"


# ── HTTP 404 ──────────────────────────────────────────────────────────────────

class NotFoundError(AppError):
    status_code = 404
    error_code = "NOT_FOUND"


# ── HTTP 409 ──────────────────────────────────────────────────────────────────

class ConflictError(AppError):
    status_code = 409
    error_code = "CONFLICT"


# ── HTTP 422 ──────────────────────────────────────────────────────────────────

class UnprocessableError(AppError):
    status_code = 422
    error_code = "UNPROCESSABLE"


# ── HTTP 429 ──────────────────────────────────────────────────────────────────

class RateLimitError(AppError):
    status_code = 429
    error_code = "RATE_LIMITED"


# ── HTTP 503 ──────────────────────────────────────────────────────────────────

class ServiceUnavailableError(AppError):
    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"


# ── Domain-specific ───────────────────────────────────────────────────────────

class ModelProviderError(AppError):
    """Raised when an AI model provider fails to respond."""
    status_code = 502
    error_code = "MODEL_PROVIDER_ERROR"


class RAGPipelineError(AppError):
    """Raised when a RAG pipeline encounters an unrecoverable error."""
    status_code = 500
    error_code = "RAG_PIPELINE_ERROR"


class OrchestratorError(AppError):
    """Raised when the orchestrator cannot produce a valid response."""
    status_code = 500
    error_code = "ORCHESTRATOR_ERROR"


class KnowledgeIngestionError(AppError):
    """Raised when document ingestion fails."""
    status_code = 422
    error_code = "INGESTION_ERROR"


class WebSearchError(AppError):
    """Raised when Tavily search fails."""
    status_code = 502
    error_code = "WEB_SEARCH_ERROR"


class SlotConfigurationError(AppError):
    """Raised when a slot cannot be configured with the given model/RAG combo."""
    status_code = 400
    error_code = "SLOT_CONFIG_ERROR"
