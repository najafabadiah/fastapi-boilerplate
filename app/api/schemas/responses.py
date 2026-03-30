"""Generic response envelope schemas for all API endpoints.

Provides type-safe, self-documenting response wrappers that:
- Auto-generate meta.timestamp via default_factory (no manual datetime.now() needed)
- Enable FastAPI response_model validation and OpenAPI schema generation
- Enforce consistent envelope structure across all endpoints
"""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

from app.utils.time_utils import utc_now_iso

T = TypeVar("T")


class MetaResponse(BaseModel):
    """Response metadata automatically populated for every response."""

    timestamp: str = Field(default_factory=utc_now_iso)


class PaginationInfo(BaseModel):
    """Pagination metadata for list responses."""

    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


class APIResponse(BaseModel, Generic[T]):
    """Single-item success response envelope."""

    success: bool = True
    data: T
    meta: MetaResponse = Field(default_factory=MetaResponse)


class PaginatedAPIResponse(BaseModel, Generic[T]):
    """Paginated list success response envelope."""

    success: bool = True
    data: list[T]
    pagination: PaginationInfo
    meta: MetaResponse = Field(default_factory=MetaResponse)
