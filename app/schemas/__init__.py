"""Pydantic schemas (request/response models)."""

from app.schemas.ai import (
    ConsultMessage,
    ConsultRequest,
    ConsultResponse,
    MatchRankedItem,
    MatchRequest,
    MatchResponse,
)
from app.schemas.catalog import CategoryRead, ExpertRead, ProblemRead
from app.schemas.common import HealthResponse, TokenResponse
from app.schemas.deal import ClaimRequest, DealCreate, DealRead, OfferRequest, ReviewRequest
from app.schemas.message import MessageCreate, MessageRead
from app.schemas.upload import UploadRead
from app.schemas.user import (
    BecomeExpertRequest,
    ExpertApplicationRead,
    ExpertDocumentsRequest,
    RejectRequest,
    UserRead,
)

__all__ = [
    "TokenResponse",
    "HealthResponse",
    "UserRead",
    "BecomeExpertRequest",
    "ExpertDocumentsRequest",
    "RejectRequest",
    "ExpertApplicationRead",
    "CategoryRead",
    "ProblemRead",
    "ExpertRead",
    "DealCreate",
    "ClaimRequest",
    "OfferRequest",
    "ReviewRequest",
    "DealRead",
    "MessageCreate",
    "MessageRead",
    "ConsultMessage",
    "ConsultRequest",
    "ConsultResponse",
    "MatchRequest",
    "MatchRankedItem",
    "MatchResponse",
    "UploadRead",
]
