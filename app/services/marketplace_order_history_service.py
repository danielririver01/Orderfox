"""Pedidos marketplace visibles para su cliente propietario."""

from sqlalchemy.orm import joinedload, selectinload

from app.models import Order, OrderItem, db

PAGE_SIZE = 20

_ORDER_OPTIONS = (
    joinedload(Order.restaurant),
    selectinload(Order.items).joinedload(OrderItem.product),
)


def customer_orders(customer_id, before_id=None):
    query = (
        db.select(Order)
        .where(Order.customer_id == customer_id, Order.channel == 'marketplace')
        .options(*_ORDER_OPTIONS)
        .order_by(Order.id.desc())
        .limit(PAGE_SIZE + 1)
    )
    if before_id is not None:
        query = query.where(Order.id < before_id)
    rows = db.session.scalars(query).all()
    orders = rows[:PAGE_SIZE]
    return orders, orders[-1].id if len(rows) > PAGE_SIZE else None


def customer_order(customer_id, order_id):
    return db.session.scalar(
        db.select(Order)
        .where(Order.id == order_id, Order.customer_id == customer_id, Order.channel == 'marketplace')
        .options(*_ORDER_OPTIONS)
    )
