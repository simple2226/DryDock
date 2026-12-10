import uuid

from db import get_db
from fastapi import APIRouter, Depends

from backend.auth import require_admin
from backend.models import ProductCreate

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats")
async def stats(admin: dict = Depends(require_admin)):
    db = get_db()
    return {
        "users": await db.users.count_documents({}),
        "orders": await db.orders.count_documents({}),
        "products": await db.products.count_documents({}),
    }


@router.post("/products")
async def create_product(body: ProductCreate, admin: dict = Depends(require_admin)):
    product = body.model_dump()
    product["id"] = str(uuid.uuid4())
    await get_db().products.insert_one(product)
    product.pop("_id", None)
    return product
