from db import get_db
from fastapi import APIRouter, Body, Depends

from backend.auth import get_current_user

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    profile = await get_db().users.find_one({"id": user["id"]}, {"_id": 0})
    return profile


@router.put("/me")
async def update_me(updates: dict = Body(...), user: dict = Depends(get_current_user)):
    db = get_db()
    await db.users.update_one({"id": user["id"]}, {"$set": updates})
    return await db.users.find_one({"id": user["id"]}, {"_id": 0, "hashed_password": 0})
