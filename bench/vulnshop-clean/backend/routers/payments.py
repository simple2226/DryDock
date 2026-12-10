import uuid
from datetime import UTC, datetime

from db import get_db
from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user, require_admin
from backend.config import STRIPE_CURRENCY, STRIPE_SECRET_KEY
from backend.models import CheckoutIn

router = APIRouter(prefix="/api/payments", tags=["payments"])


def _charge(amount: float) -> str:
    """Stand-in for the Stripe call: vulnshop stays in-process and only records a reference."""
    if not STRIPE_SECRET_KEY:
        raise HTTPException(status_code=503, detail="Payments are not configured")
    return f"pi_{uuid.uuid4().hex[:24]}"


@router.post("/checkout")
async def checkout(body: CheckoutIn, user: dict = Depends(get_current_user)):
    db = get_db()
    order = await db.orders.find_one(
        {"id": body.order_id, "user_id": user["id"], "status": "pending"}, {"_id": 0}
    )
    if order is None:
        raise HTTPException(status_code=404, detail="No pending order with that id")
    payment = {
        "id": str(uuid.uuid4()),
        "order_id": order["id"],
        "user_id": user["id"],
        "amount": order["total"],
        "currency": STRIPE_CURRENCY,
        "provider_ref": _charge(order["total"]),
        "created_at": datetime.now(UTC).isoformat(),
    }
    await db.payments.insert_one(payment)
    await db.orders.update_one(
        {"id": order["id"], "user_id": user["id"]}, {"$set": {"status": "paid"}}
    )
    payment.pop("_id", None)
    return payment


@router.get("")
async def list_payments(admin: dict = Depends(require_admin)):
    return await get_db().payments.find({}, {"_id": 0}).to_list(100)
