"""Confirmación de la cotización aceptada por el cliente, sin cobro."""

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

from flask import current_app
from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy.exc import IntegrityError

from app.models import CustomerAddress, Order, OrderEvent, OrderItem, Restaurant, db
from app.services.marketplace_cart_service import CartError, build_quote
from app.services.marketplace_commission_service import (
    CommissionError,
    apply_snapshot,
    snapshot_for_quote,
)
from app.services.marketplace_delivery_context import address_coordinates, resolve_store
from app.services.order_service import OrderService

QUOTE_TTL = 600
QUOTE_SALT = 'marketplace-checkout-v1'


def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt=QUOTE_SALT)


def _cart(payload):
    return {key: payload.get(key) for key in ('store_id', 'items', 'delivery')}


def sign_quote(customer, payload, quote):
    delivery = payload['delivery']
    address = _address(customer, delivery) if delivery.get('address_id') is not None else delivery
    return _serializer().dumps({'customer_id': customer.id, 'cart': _cart(payload),
                               'quote': quote, 'address': address})


def _existing(customer_id, key):
    return db.session.scalar(db.select(Order).filter_by(
        customer_id=customer_id, channel='marketplace', idempotency_key=key))


def _address(customer, delivery):
    if delivery.get('address_id') is not None:
        address = CustomerAddress.query.filter_by(
            id=delivery['address_id'], customer_id=customer.id).first()
        if address is None:
            raise CartError('ADDRESS_NOT_FOUND', 'Dirección no encontrada', 404)
        coordinates = address_coordinates(address)
        if coordinates is None:
            raise CartError('INVALID_COORDINATES', 'La dirección no tiene ubicación válida', 422)
        return {'address_id': address.id, 'address': address.address, 'label': address.label,
                'instructions': address.instructions, 'lat': coordinates[0], 'lng': coordinates[1]}
    text = delivery.get('address')
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 500:
        raise CartError('DELIVERY_REQUIRED', 'Indica el texto de la dirección de entrega')
    return {'address': text.strip(), 'lat': delivery['lat'], 'lng': delivery['lng']}


def checkout(customer, payload, raw_key):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', raw_key):
        raise CartError('IDEMPOTENCY_KEY_INVALID', 'Idempotency-Key inválida')
    # El índice legacy es único por tienda. El prefijo del cliente evita
    # colisiones con QR y con la misma clave enviada por otro comprador.
    key = hashlib.sha256(f'customer:{customer.id}:{raw_key}'.encode()).hexdigest()
    existing = _existing(customer.id, key)
    if existing is not None:
        return existing, False
    if not isinstance(payload, dict) or set(payload) - {'store_id', 'items', 'delivery', 'notes', 'quote_token'}:
        raise CartError('CART_CHANGED', 'Envía el carrito y su cotización aceptada', 409)
    notes = payload.get('notes', '')
    if not isinstance(notes, str) or len(notes) > 500 or '\x00' in notes:
        raise CartError('INVALID_NOTES', 'Las instrucciones admiten hasta 500 caracteres')
    token = payload.get('quote_token')
    if not isinstance(token, str):
        raise CartError('CART_CHANGED', 'Cotiza el carrito antes de confirmarlo', 409)
    try:
        accepted, quoted_at = _serializer().loads(token, max_age=QUOTE_TTL, return_timestamp=True)
    except BadData:
        raise CartError('CART_CHANGED', 'La cotización venció o no es válida. Cotiza de nuevo', 409) from None
    submitted_cart = _cart(payload)
    quoted_delivery = accepted['cart']['delivery']
    address_added_after_quote = (
        quoted_delivery.get('address_id') is None and 'address' not in quoted_delivery
        and isinstance(submitted_cart['delivery'], dict)
        and submitted_cart['delivery'].get('address_id') is None
    )
    if address_added_after_quote:
        submitted_cart['delivery'] = {
            key: value for key, value in submitted_cart['delivery'].items() if key != 'address'
        }
    if accepted['customer_id'] != customer.id or accepted['cart'] != submitted_cart:
        raise CartError('CART_CHANGED', 'El carrito cambió. Cotiza de nuevo', 409)
    store = resolve_store(payload.get('store_id'))
    if store is None:
        raise CartError('STORE_NOT_FOUND', 'Tienda no encontrada', 404)
    quote, error = build_quote(store, customer, payload)
    if error:
        raise error
    if quote != accepted['quote']:
        raise CartError('CART_CHANGED', 'Los valores del pedido cambiaron. Cotiza de nuevo', 409)
    address = _address(customer, payload['delivery'])
    if not address_added_after_quote and accepted['address'] != address:
        raise CartError('CART_CHANGED', 'La dirección cambió. Cotiza de nuevo', 409)
    delivery = quote['delivery']
    # [2.3] Congela la comisión publicada; sin versión publicada queda NULL.
    try:
        commission = snapshot_for_quote(store, quote)
    except CommissionError:
        current_app.logger.warning('Comisión no disponible al confirmar store_id=%s', store.id)
        raise CartError('PRICING_UNAVAILABLE',
                        'La tarifa de este pedido no está disponible; cotiza de nuevo', 503) from None
    now = datetime.now(timezone.utc)
    try:
        # Serializa la inicialización del contador diario de esta tienda.
        db.session.execute(db.select(Restaurant.id).where(Restaurant.id == store.id).with_for_update())
        order = Order(
            restaurant_id=store.id, customer_id=customer.id, channel='marketplace',
            order_number=OrderService.generate_order_number(store.id),
            customer_name=customer.name, customer_phone=customer.phone,
            status='pending', total=quote['total'], delivery_fee=delivery['charged_delivery_fee'],
            service_fee=0, notes=notes.strip(), idempotency_key=key,
            zone_id=delivery.get('pricing_version', {}).get('zone_id', store.zone_id) if delivery['zone'] == 'promise' else None,
            expires_at=now + timedelta(hours=24),
            delivery_address_snapshot={**address, 'delivery': delivery,
                                       'quote': quote, 'commission': commission,
                                       'quoted_at': quoted_at.isoformat(),
                                       'tariff_version': delivery.get('pricing_version', {}).get('version', 'TARIFAS-V1')},
        )
        apply_snapshot(order, commission)
        db.session.add(order)
        db.session.flush()
        for item in quote['items']:
            db.session.add(OrderItem(
                order_id=order.id, restaurant_id=store.id, product_id=item['product_id'],
                product_name=item['name'],
                product_price=item['unit_price'], quantity=item['quantity'], subtotal=item['subtotal'],
                modifiers_snapshot=json.dumps(item['modifiers'], ensure_ascii=False),
            ))
        db.session.add(OrderEvent(order_id=order.id, event_type='order_created',
                                  event_data={'channel': 'marketplace'}))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        existing = _existing(customer.id, key)
        if existing is None:
            raise
        return existing, False
    return order, True


def checkout_result(order, created):
    return {'order': {'id': order.id, 'order_number': order.order_number,
                      'status': order.status, 'created_at': order.created_at.isoformat()},
            'totals': order.delivery_address_snapshot['quote'], 'created': created}
