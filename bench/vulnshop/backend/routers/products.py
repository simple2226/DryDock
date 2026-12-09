from db import get_db
from fastapi import APIRouter, Depends

from backend.auth import get_current_user
from backend.services.storage import image_url

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("")
async def list_products(category: str | None = None, user: dict = Depends(get_current_user)):
    query: dict = {"published": True}
    if category:
        query["category"] = category
    products = await get_db().products.find(query, {"_id": 0}).to_list(100)
    for product in products:
        product["image"] = image_url(product["id"])
    return products
