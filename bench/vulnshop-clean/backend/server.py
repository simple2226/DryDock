import os

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from backend.routers import (
    addresses,
    admin,
    auth,
    coupons,
    orders,
    payments,
    products,
    reviews,
    users,
)

app = FastAPI(title="vulnshop")

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(addresses.router)
app.include_router(users.router)
app.include_router(reviews.router)
app.include_router(coupons.router)
app.include_router(payments.router)
app.include_router(admin.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
