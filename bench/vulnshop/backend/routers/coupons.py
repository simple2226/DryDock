import uuid

from db import get_db
from fastapi import APIRouter, Depends, HTTPException, Request

from backend.auth import get_current_user

router = APIRouter(prefix="/api/coupons", tags=["coupons"])


@router.post("/redeem")
async def redeem_coupon(request: Request, user: dict = Depends(get_current_user)):
    body = await request.json()
    db = get_db()
    coupon = await db.coupons.find_one({"code": body.get("code"), "active": True}, {"_id": 0})
    if coupon is None:
        raise HTTPException(status_code=404, detail="Invalid coupon")
    await db.users.update_one({"id": user["id"]}, {"$inc": {"credits": coupon["amount"]}})
    await db.redemptions.insert_one(
        {"id": str(uuid.uuid4()), "user_id": user["id"], "coupon_id": coupon["id"]}
    )
    return {"credited": coupon["amount"]}
