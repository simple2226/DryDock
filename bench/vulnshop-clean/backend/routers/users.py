from db import get_db
from fastapi import APIRouter, Depends

from backend.auth import get_current_user
from backend.models import ProfileUpdate

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    profile = await get_db().users.find_one({"id": user["id"]}, {"_id": 0, "hashed_password": 0})
    return profile


@router.put("/me")
async def update_me(body: ProfileUpdate, user: dict = Depends(get_current_user)):
    db = get_db()
    changes = body.model_dump(exclude_unset=True)
    if changes:
        await db.users.update_one({"id": user["id"]}, {"$set": changes})
    return await db.users.find_one({"id": user["id"]}, {"_id": 0, "hashed_password": 0})
