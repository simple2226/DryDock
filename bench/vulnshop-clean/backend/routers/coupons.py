import uuid

from db import get_db
from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user
from backend.models import CouponRedeemIn

router = APIRouter(prefix="/api/coupons", tags=["coupons"])


@router.post("/redeem")
async def redeem_coupon(body: CouponRedeemIn, user: dict = Depends(get_current_user)):
    db = get_db()
    coupon = await db.coupons.find_one({"code": body.code, "active": True}, {"_id": 0})
    if coupon is None:
        raise HTTPException(status_code=404, detail="Invalid coupon")
    await db.users.update_one({"id": user["id"]}, {"$inc": {"credits": coupon["amount"]}})
    await db.redemptions.insert_one(
        {"id": str(uuid.uuid4()), "user_id": user["id"], "coupon_id": coupon["id"]}
    )
    return {"credited": coupon["amount"]}
