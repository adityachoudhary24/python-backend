from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

import n_plus_one
import payments
from rate_limiter import RateLimiter


def test_limit():
    r = RateLimiter()
    assert all(r.allow("a", t) for t in range(5))
    assert not r.allow("a", 5)


def test_boundary_exactly_60s():
    r = RateLimiter()
    for _ in range(5):
        r.allow("a", 0)
    assert not r.allow("a", 59.999)
    assert r.allow("a", 60)


def test_users_independent():
    r = RateLimiter()
    for _ in range(5):
        r.allow("a", 0)
    assert r.allow("b", 0)


def test_payments_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(payments, "DB", str(tmp_path / "p.db"))
    calls, real = [], payments.charge
    monkeypatch.setattr(payments, "charge",
                        lambda p, k: calls.append(k) or real(p, k))
    client = TestClient(payments.app)

    def post(amount=100):
        return client.post("/payments", json={"amount": amount},
                           headers={"Idempotency-Key": "k1"})

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: post(), range(8)))
    assert len(calls) == 1
    assert {r.status_code for r in results} <= {200, 409}
    assert post().status_code == 200
    assert post(200).status_code == 422
    assert len(calls) == 1


def test_query_counts():
    db, seen = n_plus_one.setup(), []
    db.set_trace_callback(seen.append)
    old = n_plus_one.before(db)
    assert len(seen) == 51
    seen.clear()
    assert n_plus_one.after(db) == old
    assert len(seen) == 1
