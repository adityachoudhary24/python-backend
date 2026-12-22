"""N+1 (51 queries) versus a single JOIN, for 50 orders."""
import sqlite3


def setup():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE orders (id INTEGER PRIMARY KEY,
                             customer_id INTEGER REFERENCES customers(id));""")
    db.executemany("INSERT INTO customers VALUES (?, ?)",
                   [(i, f"Customer {i}") for i in range(1, 51)])
    db.executemany("INSERT INTO orders VALUES (?, ?)",
                   [(i, i) for i in range(1, 51)])
    return db


def before(db):
    """1 query for orders, then 1 more per order."""
    orders = db.execute(
        "SELECT id, customer_id FROM orders ORDER BY id LIMIT 50").fetchall()
    return [(oid, db.execute("SELECT name FROM customers WHERE id = ?",
                             (cid,)).fetchone()[0]) for oid, cid in orders]


def after(db):
    """1 query."""
    return db.execute("""SELECT o.id, c.name FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        ORDER BY o.id LIMIT 50""").fetchall()
