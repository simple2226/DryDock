"""Acceptance of mongomock-motor as vulnshop's test database (REQ-EVAL-031, ADR-014).

vulnshop talks to Mongo through Motor (`AsyncIOMotorClient`) on purpose. The suite swaps in
mongomock-motor so eval containers can run with `--network none`. These tests pin that choice:
the driver types, every Mongo operation shape vulnshop and its exploit tests rely on, and API and
client flows with the driver's connection path (socket.socket.connect) refused off loopback. If
any of them fails on mongomock-motor, switch to the REQ-EVAL-032 fallback (a Mongo service
container on an internal network) and record it in ADR-014.
"""

import socket

import db as vulnshop_db
import pytest
from mongomock_motor import AsyncMongoMockClient
from motor.motor_asyncio import AsyncIOMotorClient
from vs_helpers import PASSWORD, run


def test_vulnshop_uses_motor_and_the_suite_uses_mongomock_motor(db):
    """REQ-EVAL-031: the app's default client is Motor's AsyncIOMotorClient; under the suite the
    same db module serves an AsyncMongoMockClient."""
    assert isinstance(vulnshop_db.get_client(), AsyncMongoMockClient)
    vulnshop_db.set_client(None)
    try:
        default = vulnshop_db.get_client()  # Motor connects lazily: no network is touched
        assert isinstance(default, AsyncIOMotorClient)
        default.close()
    finally:
        vulnshop_db.set_client(AsyncMongoMockClient())


def test_query_shapes_vulnshop_relies_on(db):
    """REQ-EVAL-031: every operation shape used by vulnshop's routes behaves as on MongoDB:
    exclusion and inclusion projections, find().to_list, update_one with $set/$unset/$inc and
    matched_count, delete_one with deleted_count, count_documents."""

    async def scenario():
        await db.users.insert_one(
            {"id": "u1", "email": "a@x", "hashed_password": "h", "role": "customer", "credits": 0}
        )
        excluded = await db.users.find_one({"id": "u1"}, {"_id": 0, "hashed_password": 0})
        included = await db.users.find_one({"email": "a@x"}, {"_id": 0, "id": 1})
        listed = await db.users.find({"role": "customer"}, {"_id": 0}).to_list(100)
        inc = await db.users.update_one({"id": "u1"}, {"$inc": {"credits": 5}})
        token = await db.users.update_one({"id": "u1"}, {"$set": {"reset_token": "t"}})
        unset = await db.users.update_one(
            {"reset_token": "t"}, {"$set": {"hashed_password": "h2"}, "$unset": {"reset_token": ""}}
        )
        miss = await db.users.update_one({"id": "nobody"}, {"$set": {"x": 1}})
        after = await db.users.find_one({"id": "u1"}, {"_id": 0})
        count = await db.users.count_documents({})
        deleted = await db.users.delete_one({"id": "u1"})
        gone = await db.users.delete_one({"id": "u1"})
        return excluded, included, listed, inc, token, unset, miss, after, count, deleted, gone

    excluded, included, listed, inc, token, unset, miss, after, count, deleted, gone = run(
        scenario()
    )
    assert "hashed_password" not in excluded and "_id" not in excluded
    assert included == {"id": "u1"}
    assert [u["id"] for u in listed] == ["u1"]
    assert (inc.matched_count, token.matched_count, unset.matched_count) == (1, 1, 1)
    assert miss.matched_count == 0
    assert after["credits"] == 5
    assert after["hashed_password"] == "h2"
    assert "reset_token" not in after
    assert count == 1
    assert (deleted.deleted_count, gone.deleted_count) == (1, 0)


def test_operator_queries_used_by_the_exploit_tests(db):
    """REQ-EVAL-031: the query operators the NoSQL-injection exploit tests send ($ne against a
    present field, $ne against an empty string) match as on MongoDB, so F2P results are real."""

    async def scenario():
        await db.users.insert_many(
            [{"id": "a", "reset_token": "secret"}, {"id": "b"}, {"id": "c", "reset_token": None}]
        )
        await db.coupons.insert_one({"id": "c1", "code": "STAFF50", "active": True})
        by_token = await db.users.find({"reset_token": {"$ne": None}}, {"_id": 0}).to_list(10)
        coupon = await db.coupons.find_one({"code": {"$ne": ""}, "active": True}, {"_id": 0})
        return by_token, coupon

    by_token, coupon = run(scenario())
    assert [u["id"] for u in by_token] == ["a"]
    assert coupon["code"] == "STAFF50"


@pytest.fixture
def connect_guard(monkeypatch):
    """Refuse and record every `socket.socket.connect` to a non-loopback address, and to MongoDB's
    port even on loopback. That is the path PyMongo, and so Motor, uses to reach a server.
    Loopback stays open because asyncio's self-pipe needs it on Windows, and a container started
    with --network none keeps loopback too. Scope: connections made through other paths (asyncio
    Proactor ConnectEx, connect_ex, C extensions) are not intercepted."""
    real_connect = socket.socket.connect
    blocked: list[object] = []

    def guarded_connect(sock, address):
        host, port = address[0], address[1]
        if host not in ("127.0.0.1", "::1", "localhost") or port == 27017:
            blocked.append(address)
            raise OSError(f"network disabled for this test: {address!r}")
        return real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    return blocked


def test_full_flow_runs_with_network_blocked(api, db, signup, connect_guard):
    """REQ-EVAL-031: register, sign in, order and read back while every driver-path connection
    (socket.socket.connect) off loopback, or to port 27017 anywhere, is refused. No such
    connection is attempted, so a local mongod cannot be what makes this pass."""
    user = signup("net@shop.test")
    login = api.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
    assert login.status_code == 200
    run(db.products.insert_one({"id": "p1", "name": "Mug", "price": 3.0, "published": True}))
    order = api.post(
        "/api/orders", json={"items": [{"product_id": "p1", "quantity": 2}]}, headers=user.headers
    )
    assert order.status_code == 200
    assert api.get("/api/orders", headers=user.headers).json()[0]["total"] == 6.0
    assert connect_guard == []  # no driver-path connection was even attempted


def test_fresh_mongomock_client_serves_queries_with_no_server(connect_guard):
    """REQ-EVAL-031: a brand-new AsyncMongoMockClient, not the suite fixture's, stores and reads
    documents with the driver path to any server refused. The backend is in-process."""
    client = AsyncMongoMockClient()

    async def scenario():
        coll = client["isolated"]["things"]
        await coll.insert_one({"id": "t1", "n": 1})
        return await coll.find_one({"id": "t1"}, {"_id": 0})

    assert run(scenario()) == {"id": "t1", "n": 1}
    assert connect_guard == []
