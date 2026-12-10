import uuid

from db import get_db
from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user
from backend.models import AddressIn

router = APIRouter(prefix="/api/addresses", tags=["addresses"])


@router.get("")
async def list_addresses(user: dict = Depends(get_current_user)):
    return await get_db().addresses.find({"user_id": user["id"]}, {"_id": 0}).to_list(50)


@router.post("")
async def add_address(body: AddressIn, user: dict = Depends(get_current_user)):
    address = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "line1": body.line1,
        "city": body.city,
        "zip": body.zip,
    }
    await get_db().addresses.insert_one(address)
    address.pop("_id", None)
    return address


@router.delete("/{address_id}")
async def delete_address(address_id: str, user: dict = Depends(get_current_user)):
    result = await get_db().addresses.delete_one({"id": address_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Address not found")
    return {"ok": True}
