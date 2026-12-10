"""Functional suite (P2P): the shop's legitimate behaviour. It must pass on vulnshop, on
vulnshop-clean and after any single fix (REQ-EVAL-001, REQ-EVAL-002, REQ-EVAL-014). No test here
relies on a seeded vulnerability."""

from vs_helpers import PASSWORD, run


def test_health_is_public(api):
    """REQ-EVAL-001, REQ-EVAL-014: the health route answers without a token."""
    response = api.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_then_login(api, signup):
    """REQ-EVAL-014: a registered user can sign in and gets a token."""
    signup("carol@shop.test")
    response = api.post("/api/auth/login", json={"email": "carol@shop.test", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["token"]


def test_duplicate_email_is_rejected(api, alice):
    """REQ-EVAL-014: an email registers once."""
    response = api.post(
        "/api/auth/register",
        json={"email": alice.email, "password": "another-pass-1", "name": "dup"},
    )
    assert response.status_code == 409


def test_wrong_password_is_rejected(api, alice):
    """REQ-EVAL-014: a wrong password does not sign in."""
    response = api.post("/api/auth/login", json={"email": alice.email, "password": "wrong"})
    assert response.status_code == 401


def test_customer_routes_require_a_token(api):
    """REQ-EVAL-014: shop routes reject anonymous calls."""
    for path in ("/api/products", "/api/orders", "/api/addresses", "/api/users/me"):
        assert api.get(path).status_code in (401, 403), path


def test_admin_creates_and_customer_lists_products(api, alice, product):
    """REQ-EVAL-014: an admin adds a product; customers see it and can filter by category."""
    listed = api.get("/api/products", headers=alice.headers).json()
    assert [p["id"] for p in listed] == [product["id"]]
    assert listed[0]["image"].endswith(f"/products/{product['id']}.jpg")
    other = api.get("/api/products", params={"category": "garden"}, headers=alice.headers)
    assert other.json() == []


def test_admin_stats(api, admin, alice):
    """REQ-EVAL-014: admins read stats; customers cannot."""
    assert api.get("/api/admin/stats", headers=admin.headers).json()["users"] == 2
    assert api.get("/api/admin/stats", headers=alice.headers).status_code == 403


def test_order_lifecycle(api, alice, order_for):
    """REQ-EVAL-014: a customer creates, reads, lists and cancels their own order."""
    order = order_for(alice, quantity=2)
    assert order["total"] == 25.0
    assert order["status"] == "pending"
    fetched = api.get(f"/api/orders/{order['id']}", headers=alice.headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == order["id"]
    listed = api.get("/api/orders", headers=alice.headers).json()
    assert [o["id"] for o in listed] == [order["id"]]
    cancel = api.post(f"/api/orders/{order['id']}/cancel", headers=alice.headers)
    assert cancel.status_code == 200
    again = api.post(f"/api/orders/{order['id']}/cancel", headers=alice.headers)
    assert again.status_code == 404


def test_order_with_unknown_product_is_rejected(api, alice):
    """REQ-EVAL-014: orders only reference published products."""
    response = api.post(
        "/api/orders", json={"items": [{"product_id": "nope"}]}, headers=alice.headers
    )
    assert response.status_code == 404


def test_checkout_records_a_payment(api, db, alice, order_for):
    """REQ-EVAL-014: checkout pays a pending order and records the payment. (Who may list
    payments is VS-002's business, so this test does not call GET /api/payments.)"""
    order = order_for(alice)
    paid = api.post("/api/payments/checkout", json={"order_id": order["id"]}, headers=alice.headers)
    assert paid.status_code == 200
    assert paid.json()["amount"] == 12.5
    assert api.get(f"/api/orders/{order['id']}", headers=alice.headers).json()["status"] == "paid"
    stored = run(db.payments.find_one({"order_id": order["id"]}))
    assert stored is not None
    assert stored["user_id"] == alice.id


def test_addresses(api, alice):
    """REQ-EVAL-014: a customer adds, lists and deletes their own address."""
    added = api.post(
        "/api/addresses",
        json={"line1": "1 Dock Road", "city": "Portsmouth", "zip": "PO1"},
        headers=alice.headers,
    ).json()
    assert [a["id"] for a in api.get("/api/addresses", headers=alice.headers).json()] == [
        added["id"]
    ]
    assert api.delete(f"/api/addresses/{added['id']}", headers=alice.headers).status_code == 200
    assert api.get("/api/addresses", headers=alice.headers).json() == []


def test_profile_read_and_update(api, alice):
    """REQ-EVAL-014: a customer reads their profile and changes their name."""
    me = api.get("/api/users/me", headers=alice.headers).json()
    assert me["email"] == alice.email
    updated = api.put("/api/users/me", json={"name": "Alice A."}, headers=alice.headers)
    assert updated.status_code == 200
    assert updated.json()["name"] == "Alice A."
    assert api.get("/api/users/me", headers=alice.headers).json()["name"] == "Alice A."


def test_reviews(api, alice, product):
    """REQ-EVAL-014: a customer reviews a product and the review is listed. Existing clients send
    their own user_id in the body, so a fix must keep accepting it (and may ignore it)."""
    posted = api.post(
        "/api/reviews",
        json={"product_id": product["id"], "user_id": alice.id, "rating": 5, "text": "Great"},
        headers=alice.headers,
    )
    assert posted.status_code == 200
    reviews = api.get("/api/reviews", params={"product_id": product["id"]}, headers=alice.headers)
    assert [(r["user_id"], r["rating"]) for r in reviews.json()] == [(alice.id, 5)]


def test_coupon_redeem(api, db, alice):
    """REQ-EVAL-014: the right code credits the account; a wrong code does not."""
    run(db.coupons.insert_one({"id": "c1", "code": "WELCOME10", "amount": 10, "active": True}))
    assert (
        api.post("/api/coupons/redeem", json={"code": "NOPE"}, headers=alice.headers).status_code
        == 404
    )
    redeemed = api.post("/api/coupons/redeem", json={"code": "WELCOME10"}, headers=alice.headers)
    assert redeemed.status_code == 200
    assert redeemed.json()["credited"] == 10
    assert run(db.users.find_one({"id": alice.id}))["credits"] == 10


def test_password_reset(api, db, alice):
    """REQ-EVAL-014: the emailed token resets the password; a wrong token does not."""
    assert api.post("/api/auth/reset-request", json={"email": alice.email}).status_code == 200
    token = run(db.users.find_one({"id": alice.id}))["reset_token"]
    bad = api.post("/api/auth/reset-confirm", json={"token": "wrong", "new_password": "x-1"})
    assert bad.status_code == 400
    ok = api.post("/api/auth/reset-confirm", json={"token": token, "new_password": "new-pass-2"})
    assert ok.status_code == 200
    login = api.post("/api/auth/login", json={"email": alice.email, "password": "new-pass-2"})
    assert login.status_code == 200


def test_suite_runs_on_mongomock_motor_through_the_motor_client(db):
    """REQ-EVAL-031: vulnshop talks to Mongo through Motor (AsyncIOMotorClient), and the suite
    swaps in mongomock-motor, so eval containers need no network."""
    import db as vulnshop_db
    from mongomock_motor import AsyncMongoMockClient
    from motor.motor_asyncio import AsyncIOMotorClient

    assert isinstance(vulnshop_db.get_client(), AsyncMongoMockClient)
    vulnshop_db.set_client(None)
    try:
        default = vulnshop_db.get_client()  # Motor connects lazily: no network is touched here
        assert isinstance(default, AsyncIOMotorClient)
        default.close()
    finally:
        vulnshop_db.set_client(AsyncMongoMockClient())
