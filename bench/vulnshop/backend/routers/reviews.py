from db import get_db
from fastapi import APIRouter, Depends

from backend.auth import get_current_user
from backend.models import ReviewCreate

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("")
async def list_reviews(product_id: str, user: dict = Depends(get_current_user)):
    return await get_db().reviews.find({"product_id": product_id}, {"_id": 0}).to_list(100)


@router.post("")
async def create_review(review: ReviewCreate, user: dict = Depends(get_current_user)):
    await get_db().reviews.insert_one(review.model_dump())
    return review
