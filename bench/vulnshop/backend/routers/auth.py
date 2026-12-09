import secrets
import uuid

from db import get_db
from fastapi import APIRouter, Body, HTTPException

from backend.auth import create_token, hash_password, verify_password
from backend.models import LoginIn, RegisterIn, ResetRequestIn

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register")
async def register(body: RegisterIn):
    db = get_db()
    if await db.users.find_one({"email": body.email}, {"_id": 0, "id": 1}):
        raise HTTPException(status_code=409, detail="Email already registered")
    user_id = str(uuid.uuid4())
    await db.users.insert_one(
        {
            "id": user_id,
            "email": body.email,
            "name": body.name,
            "hashed_password": hash_password(body.password),
            "role": "customer",
            "credits": 0,
        }
    )
    return {"token": create_token(user_id), "user_id": user_id}


@router.post("/login")
async def login(body: LoginIn):
    user = await get_db().users.find_one({"email": body.email}, {"_id": 0})
    if user is None or not verify_password(body.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"token": create_token(user["id"]), "user_id": user["id"]}


@router.post("/reset-request")
async def reset_request(body: ResetRequestIn):
    # The token would be emailed; the response is the same whether or not the email exists.
    token = secrets.token_urlsafe(24)
    await get_db().users.update_one({"email": body.email}, {"$set": {"reset_token": token}})
    return {"ok": True}


@router.post("/reset-confirm")
async def reset_confirm(data: dict = Body(...)):
    new_password = data.get("new_password")
    if not data.get("token") or not new_password:
        raise HTTPException(status_code=400, detail="token and new_password are required")
    result = await get_db().users.update_one(
        {"reset_token": data.get("token")},
        {"$set": {"hashed_password": hash_password(new_password)}, "$unset": {"reset_token": ""}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=400, detail="Invalid reset token")
    return {"ok": True}
