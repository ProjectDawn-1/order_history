from fastapi import Depends, FastAPI, Query
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db import get_db
from app.models import Order, OrderItem
from app.serializers import serialize_order

app = FastAPI(title="Orders Service", version="1.4.2")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/orders")
def list_orders(
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)

    total = query.with_entities(func.count(Order.id)).scalar()

    orders = (
        query.options(
            joinedload(Order.customer),
            selectinload(Order.items).joinedload(OrderItem.product),
            selectinload(Order.payments),
            selectinload(Order.events),
        )
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    customer_ids = {o.customer_id for o in orders}
    lifetime = dict(
        db.query(Order.customer_id, func.count(Order.id))
        .filter(Order.customer_id.in_(customer_ids))
        .group_by(Order.customer_id)
        .all()
    ) if customer_ids else {}

    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "orders": [serialize_order(o, lifetime[o.customer_id]) for o in orders],
    }
