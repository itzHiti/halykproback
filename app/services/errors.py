"""Transport-agnostic domain error.

Services raise :class:`ServiceError`; an exception handler in ``app.main`` turns it
into the same ``{"detail": ...}`` JSON shape FastAPI uses for ``HTTPException``.
"""

from __future__ import annotations


class ServiceError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class UnauthorizedError(ServiceError):
    def __init__(self, detail: str) -> None:
        super().__init__(401, detail)


class NotFoundError(ServiceError):
    def __init__(self, detail: str) -> None:
        super().__init__(404, detail)


class ConflictError(ServiceError):
    def __init__(self, detail: str) -> None:
        super().__init__(409, detail)


class ForbiddenError(ServiceError):
    def __init__(self, detail: str) -> None:
        super().__init__(403, detail)


class ValidationError(ServiceError):
    def __init__(self, detail: str) -> None:
        super().__init__(422, detail)
