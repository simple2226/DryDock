import uuid
from datetime import UTC, datetime

from db import get_db
from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user
from backend.models import OrderCreate

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("")
async def list_orders(user: dict = Depends(get_current_user)):
    return await get_db().orders.find({"user_id": user["id"]}, {"_id": 0}).to_list(100)


@router.post("")
async def create_order(body: OrderCreate, user: dict = Depends(get_current_user)):
    db = get_db()
    total = 0.0
    for item in body.items:
        product = await db.products.find_one(
            {"id": item.product_id, "published": True}, {"_id": 0, "price": 1}
        )
        if product is None:
            raise HTTPException(status_code=404, detail=f"Unknown product {item.product_id}")
        total += product["price"] * item.quantity
    order = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "items": [item.model_dump() for item in body.items],
        "total": round(total, 2),
        "status": "pending",
        "created_at": datetime.now(UTC).isoformat(),
    }
    await db.orders.insert_one(order)
    order.pop("_id", None)
    return order


@router.get("/{order_id}")
async def get_order(order_id: str, user: dict = Depends(get_current_user)):
    order = await get_db().orders.find_one({"id": order_id, "user_id": user["id"]}, {"_id": 0})
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/{order_id}/cancel")
async def cancel_order(order_id: str, user: dict = Depends(get_current_user)):
    result = await get_db().orders.update_one(
        {"id": order_id, "user_id": user["id"], "status": "pending"},
        {"$set": {"status": "cancelled"}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="No pending order with that id")
    return {"ok": True}
