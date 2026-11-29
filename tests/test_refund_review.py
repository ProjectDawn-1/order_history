def order(client, oid):
    return next(o for o in client.get("/orders?page_size=200").json()["orders"] if o["id"] == oid)


def test_total_refunds_cannot_exceed_paid(client):
    amt = order(client, 5)["paid_cents"] / 100
    assert client.post("/orders/5/refunds", json={"amount": amt, "reason": "full"}, headers=H).status_code == 201
    assert client.post("/orders/5/refunds", json={"amount": amt, "reason": "again"}, headers=H).status_code == 422


def test_refund_is_exact_to_the_cent(client):
    r = client.post("/orders/6/refunds", json={"amount": 19.99, "reason": "damaged"}, headers=H)
    assert r.json()["amount_cents"] == 1999


def test_refund_does_not_raise_balance(client):
    before = order(client, 10)["balance_cents"]
    client.post("/orders/10/refunds", json={"amount": 5.0, "reason": "late"}, headers=H)
    assert order(client, 10)["balance_cents"] == before