from fastapi import Depends, FastAPI, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Order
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

    total = len(query.all())

    orders = (
        query.order_by(Order.created_at.desc(), Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "orders": [serialize_order(o) for o in orders],
    }
