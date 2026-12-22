"""Idempotent POST /payments. The PRIMARY KEY decides which request may charge."""
import hashlib
import json
import sqlite3
import uuid
from contextlib import closing

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

DB = "payments.db"
SCHEMA = """CREATE TABLE IF NOT EXISTS payments (
    idempotency_key TEXT PRIMARY KEY,
    request_hash    TEXT NOT NULL,
    response        TEXT            -- NULL while processing
)"""


def connect():
    conn = sqlite3.connect(DB, isolation_level=None, timeout=10)  # autocommit
    conn.execute(SCHEMA)
    return conn


class Payment(BaseModel):
    amount: int = Field(gt=0)  # smallest unit, e.g. paise
    currency: str = "INR"


def charge(payment, key):
    """Stand-in for a gateway. A real one should also receive the key."""
    return {"payment_id": str(uuid.uuid4()), "status": "success",
            "amount": payment.amount, "currency": payment.currency}


app = FastAPI()


@app.post("/payments")
def create_payment(payment: Payment,
                   idempotency_key: str = Header(min_length=1)):
    body = json.dumps(payment.model_dump(), sort_keys=True)
    digest = hashlib.sha256(body.encode()).hexdigest()
    with closing(connect()) as db:
        try:
            db.execute("INSERT INTO payments VALUES (?, ?, NULL)",
                       (idempotency_key, digest))
        except sqlite3.IntegrityError:
            old_hash, response = db.execute(
                "SELECT request_hash, response FROM payments "
                "WHERE idempotency_key = ?", (idempotency_key,)).fetchone()
            if old_hash != digest:
                raise HTTPException(422, "Key reused with a different body")
            if response is None:
                raise HTTPException(409, "Still processing, retry later")
            return json.loads(response)
        # If charge() fails the row stays 'processing': the outcome is unknown,
        # so it must be reconciled with the gateway, never blindly retried.
        result = charge(payment, idempotency_key)
        db.execute("UPDATE payments SET response = ? WHERE idempotency_key = ?",
                   (json.dumps(result), idempotency_key))
        return result
