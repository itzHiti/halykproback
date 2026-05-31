"""Review creation + expert rating recomputation (FRONTEND.md §6)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Deal, Review
from app.schemas.deal import ReviewRequest
from app.services import catalog
from app.services.errors import ConflictError


def add_review(db: Session, deal: Deal, payload: ReviewRequest) -> Review:
    if deal.review is not None:
        raise ConflictError("Review already exists")

    review = Review(
        deal_id=deal.id,
        expert_user_id=deal.expert_user_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(review)

    # Recompute the expert's running average rating.
    if deal.expert_user_id is not None:
        expert = catalog.get_expert_by_user(db, deal.expert_user_id)
        if expert is not None:
            expert.reviews_count += 1
            expert.rating = round(
                ((expert.rating * (expert.reviews_count - 1)) + payload.rating)
                / expert.reviews_count,
                2,
            )
    return review
