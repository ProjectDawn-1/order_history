from app.models import Order


def serialize_order(order: Order, lifetime_orders: int) -> dict:
    items = [
        {
            "sku": item.product.sku,
            "name": item.product.name,
            "quantity": item.quantity,
            "unit_price_cents": item.unit_price_cents,
            "line_total_cents": item.quantity * item.unit_price_cents,
        }
        for item in order.items
    ]
    subtotal = sum(i["line_total_cents"] for i in items)
    paid = sum(p.amount_cents for p in order.payments if p.status == "captured")

    return {
        "id": order.id,
        "status": order.status,
        "currency": order.currency,
        "created_at": order.created_at.isoformat(),
        "customer": {
            "id": order.customer.id,
            "name": order.customer.name,
            "tier": order.customer.tier,
            # Support team asked for this in ticket OPS-412 so agents can spot repeat buyers.
            "lifetime_orders": lifetime_orders,
        },
        "items": items,
        "payments": [
            {"method": p.method, "status": p.status, "amount_cents": p.amount_cents}
            for p in order.payments
        ],
        "timeline": [{"kind": e.kind, "at": e.at.isoformat()} for e in order.events],
        "subtotal_cents": subtotal,
        "paid_cents": paid,
        "balance_cents": subtotal - paid,
    }
