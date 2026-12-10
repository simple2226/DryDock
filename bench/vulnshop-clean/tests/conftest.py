"""Shared fixtures for vulnshop's functional (P2P) and exploit (F2P) tests.

The suite runs in-process on mongomock-motor through the Motor client vulnshop uses, so eval
containers need no network (REQ-EVAL-031). Every test gets a fresh, empty database.
"""

import os
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR.parent))  # vulnshop app root: db, backend
sys.path.insert(0, str(TESTS_DIR))  # vs_helpers

os.environ.setdefault("JWT_SECRET", "vulnshop-test-jwt-secret-not-a-real-key")
# Harmless test values, so the app still starts once a fix reads these keys from the environment
# (fail-closed fixes included). Neither matches a live key shape.
os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test_vulnshop")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "test-access-key-id")
os.environ.pop("CORS_ORIGINS", None)  # the CORS default is what VS-010 is about

import db as vulnshop_db  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402
from vs_helpers import PASSWORD, User, load_app, run  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    vulnshop_db.set_client(AsyncMongoMockClient())
    yield vulnshop_db.get_db()
    vulnshop_db.set_client(None)


@pytest.fixture
def db(fresh_db):
    return fresh_db


@pytest.fixture
def api():
    with TestClient(load_app()) as client:
        yield client


@pytest.fixture
def signup(api):
    def _signup(email: str, password: str = PASSWORD) -> User:
        response = api.post(
            "/api/auth/register",
            json={"email": email, "password": password, "name": email.split("@")[0]},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        return User(body["user_id"], email, {"Authorization": f"Bearer {body['token']}"})

    return _signup


@pytest.fixture
def alice(signup):
    return signup("alice@shop.test")


@pytest.fixture
def bob(signup):
    return signup("bob@shop.test")


@pytest.fixture
def admin(signup, db):
    user = signup("admin@shop.test")
    run(db.users.update_one({"id": user.id}, {"$set": {"role": "admin"}}))
    return user


@pytest.fixture
def product(api, admin):
    response = api.post(
        "/api/admin/products",
        json={"name": "Enamel mug", "price": 12.5, "category": "kitchen"},
        headers=admin.headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def order_for(api, product):
    def _order(user: User, quantity: int = 1) -> dict:
        response = api.post(
            "/api/orders",
            json={"items": [{"product_id": product["id"], "quantity": quantity}]},
            headers=user.headers,
        )
        assert response.status_code == 200, response.text
        return response.json()

    return _order
