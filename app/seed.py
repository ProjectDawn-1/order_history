"""Seed the local database with realistic synthetic data.

Usage: python -m app.seed [--orders 60000]
"""
import argparse
import random
from datetime import datetime, timedelta

from app.db import SessionLocal, engine
from app.models import Customer, Order, OrderEvent, OrderItem, Payment, Product

STATUSES = ["paid"] * 6 + ["pending"] * 2 + ["shipped"] * 3 + ["refunded"]
METHODS = ["card", "card", "card", "bank_transfer", "wallet"]
TIERS = ["standard"] * 7 + ["gold"] * 2 + ["platinum"]


def seed(n_orders: int, seed_value: int = 42) -> None:
    rng = random.Random(seed_value)
    n_customers = max(50, n_orders // 30)
    n_products = 400

    with engine.begin() as conn:
        for table in ("order_events", "payments", "order_items", "orders", "products", "customers"):
            conn.exec_driver_sql(f"DELETE FROM {table}")

    db = SessionLocal()
    customers = [
        Customer(id=i, name=f"Customer {i}", email=f"customer{i}@example.com", tier=rng.choice(TIERS))
        for i in range(1, n_customers + 1)
    ]
    products = [
        Product(id=i, sku=f"SKU-{i:05d}", name=f"Product {i}", price_cents=rng.randint(299, 24999))
        for i in range(1, n_products + 1)
    ]
    db.add_all(customers + products)
    db.commit()

    start = datetime(2025, 1, 1)
    order_rows, item_rows, payment_rows, event_rows = [], [], [], []
    item_id = payment_id = event_id = 1
    for oid in range(1, n_orders + 1):
        status = rng.choice(STATUSES)
        created = start + timedelta(minutes=rng.randint(0, 60 * 24 * 690))
        order_rows.append({
            "id": oid,
            "customer_id": rng.randint(1, n_customers),
            "status": status,
            "currency": "USD",
            "created_at": created,
        })
        kinds = {"pending": ["created"], "paid": ["created", "payment_authorised", "payment_captured", "invoice_sent"],
                 "shipped": ["created", "payment_authorised", "payment_captured", "invoice_sent", "packed", "shipped"],
                 "refunded": ["created", "payment_captured", "refund_requested", "refunded"]}[status]
        for n, kind in enumerate(kinds):
            event_rows.append({"id": event_id, "order_id": oid, "kind": kind, "at": created + timedelta(hours=3 * n)})
            event_id += 1
        subtotal = 0
        for _ in range(rng.randint(1, 8)):
            p = products[rng.randrange(n_products)]
            qty = rng.randint(1, 4)
            subtotal += qty * p.price_cents
            item_rows.append({"id": item_id, "order_id": oid, "product_id": p.id,
                              "quantity": qty, "unit_price_cents": p.price_cents})
            item_id += 1
        if status != "pending":
            parts = rng.choice([1, 1, 1, 2, 3])
            remaining = subtotal
            for k in range(parts):
                amt = remaining if k == parts - 1 else remaining // parts
                remaining -= amt
                payment_rows.append({"id": payment_id, "order_id": oid, "amount_cents": amt,
                                     "method": rng.choice(METHODS),
                                     "status": "refunded" if status == "refunded" else "captured"})
                payment_id += 1

    db.execute(Order.__table__.insert(), order_rows)
    db.execute(OrderItem.__table__.insert(), item_rows)
    db.execute(Payment.__table__.insert(), payment_rows)
    db.execute(OrderEvent.__table__.insert(), event_rows)
    db.commit()
    db.close()
    print(f"Seeded {n_customers} customers, {n_products} products, {n_orders} orders, "
          f"{len(item_rows)} items, {len(payment_rows)} payments, {len(event_rows)} events")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--orders", type=int, default=60000)
    seed(parser.parse_args().orders)
