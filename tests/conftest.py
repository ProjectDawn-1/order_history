import os
import tempfile
from datetime import datetime, timedelta

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Customer, Order, OrderEvent, OrderItem, Payment, Product  # noqa: E402


def _build_fixture_data(db):
    """Small, fully deterministic dataset: 3 customers, 5 products, 45 orders."""
    db.add_all([
        Customer(id=1, name="Ada Obi", email="ada@example.com", tier="gold"),
        Customer(id=2, name="Tunde Bello", email="tunde@example.com", tier="standard"),
        Customer(id=3, name="Mia Chen", email="mia@example.com", tier="platinum"),
    ])
    db.add_all([Product(id=i, sku=f"SKU-{i:05d}", name=f"Product {i}", price_cents=1000 * i) for i in range(1, 6)])
    start = datetime(2025, 3, 1, 9, 0)
    statuses = ["paid", "paid", "shipped", "pending", "refunded"]
    item_id = pay_id = 1
    for oid in range(1, 46):
        status = statuses[oid % 5]
        db.add(Order(id=oid, customer_id=(oid % 3) + 1, status=status, currency="USD",
                     created_at=start + timedelta(hours=oid)))
        for n, kind in enumerate(["created", "payment_captured", "invoice_sent"][: 1 if status == "pending" else 3]):
            db.add(OrderEvent(order_id=oid, kind=kind, at=start + timedelta(hours=oid, minutes=10 * n)))
        subtotal = 0
        for k in range(1, (oid % 4) + 2):
            pid = ((oid + k) % 5) + 1
            db.add(OrderItem(id=item_id, order_id=oid, product_id=pid, quantity=k, unit_price_cents=1000 * pid))
            subtotal += k * 1000 * pid
            item_id += 1
        if status != "pending":
            # Two-part payments on every third order so partial balances show up.
            parts = [subtotal] if oid % 3 else [subtotal // 2, subtotal - subtotal // 2]
            if status == "shipped" and oid % 3 == 0:
                parts = parts[:1]  # second instalment not yet captured
            for amt in parts:
                db.add(Payment(id=pay_id, order_id=oid, amount_cents=amt, method="card",
                               status="refunded" if status == "refunded" else "captured"))
                pay_id += 1
    db.commit()


@pytest.fixture(scope="session", autouse=True)
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    _build_fixture_data(db)
    db.close()
    yield
    engine.dispose()
    os.unlink(_tmp.name)


@pytest.fixture()
def client():
    return TestClient(app)
