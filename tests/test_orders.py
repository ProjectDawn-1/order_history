import json
from pathlib import Path

GOLDEN = Path(__file__).parent / "golden" / "orders_paid_page1.json"


def test_health(client):
    assert client.get("/health").json() == {"ok": True}


def test_response_matches_golden_contract(client):
    """The mobile app (v3.x) parses this payload; the shape and values must not change."""
    resp = client.get("/orders?status=paid&page=1&page_size=10")
    assert resp.status_code == 200
    assert resp.json() == json.loads(GOLDEN.read_text())


def test_pagination_returns_full_pages_without_overlap(client):
    page1 = client.get("/orders?page=1&page_size=20").json()
    page2 = client.get("/orders?page=2&page_size=20").json()
    page3 = client.get("/orders?page=3&page_size=20").json()
    assert page1["total"] == 45
    assert [len(p["orders"]) for p in (page1, page2, page3)] == [20, 20, 5]
    ids = [o["id"] for p in (page1, page2, page3) for o in p["orders"]]
    assert len(ids) == len(set(ids)) == 45
    assert ids == sorted(ids, reverse=True)  # newest first


def test_status_filter_and_total(client):
    body = client.get("/orders?status=pending&page_size=200").json()
    assert body["total"] == 9
    assert {o["status"] for o in body["orders"]} == {"pending"}


def test_money_fields(client):
    orders = {o["id"]: o for o in client.get("/orders?page_size=200").json()["orders"]}
    # Order 27: shipped, two instalments planned, only the first captured.
    o = orders[27]
    assert o["subtotal_cents"] == sum(i["line_total_cents"] for i in o["items"])
    assert o["paid_cents"] == o["subtotal_cents"] // 2
    assert o["balance_cents"] == o["subtotal_cents"] - o["paid_cents"]
    # Refunded orders have nothing captured.
    assert orders[4]["paid_cents"] == 0


def test_lifetime_orders_per_customer(client):
    orders = client.get("/orders?page_size=200").json()["orders"]
    by_customer = {}
    for o in orders:
        by_customer.setdefault(o["customer"]["id"], o["customer"]["lifetime_orders"])
    assert by_customer == {1: 15, 2: 15, 3: 15}
