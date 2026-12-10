"""Vínculo de checkout y recepción verificada; solo sandbox, sin crear cobros."""

import re
import uuid
from urllib.parse import urlsplit

import requests
from flask import current_app
from sqlalchemy import select

from app.models import Customer, Order, OrderItem, db
from app.models.mp_connect import MPConnection
from app.models.mp_payment_binding import MPPaymentBinding
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_credentials as credentials
from app.services.marketplace_mp_client import MPConnectClient, MPConnectError
from app.services.marketplace_mp_flow import operation
from app.services.marketplace_payment_observation import PaymentError, normalize
from app.services.marketplace_payment_provenance import resolve
from app.services.marketplace_payment_service import record_verified_event
from app.services.marketplace_preference_service import build_preference
from app.services.marketplace_webhook_signature import verify_signature

PATH = "/api/v1/marketplace/mp/payments/"


def _payable_order(order, customer_id, store_id=None):
    customer = db.session.get(Customer, customer_id, populate_existing=True)
    if (
        customer is None
        or not customer.is_active
        or order is None
        or order.channel != "marketplace"
        or order.customer_id != customer_id
        or (store_id is not None and order.restaurant_id != store_id)
        or order.status != "pending"
        or (order.expires_at is not None and order.expires_at <= common.now())
    ):
        raise ValueError("El pedido no está disponible para un nuevo pago")


def _binding_for_order(order, customer_id):
    """El llamador mantiene FOR UPDATE sobre el pedido y controla el commit."""
    order_id = order.id if order is not None else None
    _payable_order(order, customer_id)
    credentials.for_new_payment(order.restaurant_id)
    current = db.session.get(MPConnection, order.restaurant_id, populate_existing=True)
    # Validar el pedido completo antes de persistir el vínculo.
    items = db.session.scalars(
        select(OrderItem).where(OrderItem.order_id == order.id)
    ).all()
    build_preference(order, items, back_urls={})
    row = db.session.scalar(
        select(MPPaymentBinding).where(
            MPPaymentBinding.order_id == order_id,
            MPPaymentBinding.credential_id == current.credential_id,
        )
    )
    if row is None:
        row = MPPaymentBinding(
            id=uuid.uuid4().hex,
            order_id=order.id,
            restaurant_id=order.restaurant_id,
            customer_id=customer_id,
            credential_id=current.credential_id,
            created_at=common.now(),
        )
        db.session.add(row)
    db.session.flush()
    return row


@operation
def register_binding(order_id, *, customer_id):
    """Uso interno: customer_id procede de autenticación, nunca del JSON."""
    if type(customer_id) is not int or type(order_id) is not int:
        raise ValueError("Cliente o pedido inválido")
    order = db.session.scalar(
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    row = _binding_for_order(order, customer_id)
    db.session.commit()
    return row.id


def _binding(identifier):
    if not isinstance(identifier, str) or not re.fullmatch(r"[0-9a-f]{32}", identifier):
        raise ValueError("Vínculo inválido")
    row = db.session.get(MPPaymentBinding, identifier, populate_existing=True)
    if row is None:
        raise ValueError("Vínculo no disponible")
    return row


def prepared_preference(identifier, *, back_urls):
    """Payload para el futuro creador de preferencias; no hace POST ni cobra."""
    common.clean_session()
    row = _binding(identifier)
    order = db.session.get(Order, row.order_id, populate_existing=True)
    _payable_order(order, row.customer_id, row.restaurant_id)
    credentials.for_new_payment(row.restaurant_id)
    current = db.session.get(MPConnection, row.restaurant_id, populate_existing=True)
    if current.credential_id != row.credential_id:
        raise ValueError("Crear un vínculo para la conexión actual")
    _, _, redirect_uri = MPConnectClient._configuration()
    origin = urlsplit(redirect_uri)
    items = db.session.scalars(
        select(OrderItem).where(OrderItem.order_id == row.order_id)
    ).all()
    payload = build_preference(
        order,
        items,
        back_urls=back_urls,
        notification_url=f"{origin.scheme}://{origin.netloc}{PATH}{identifier}/notifications",
    )
    payload["metadata"]["velzia_checkout_id"] = identifier
    return payload


def receive(identifier, *, data_id, request_id, signature):
    """La firma acredita el ID; el cuerpo y el ID de entrega del aviso se ignoran."""
    common.clean_session()
    common.enabled()
    secret = current_app.config.get("MP_CONNECT_WEBHOOK_SECRET")
    if not isinstance(secret, str) or not secret:
        raise MPConnectError("La firma de notificaciones no está configurada")
    verify_signature(
        data_id=data_id, request_id=request_id, signature=signature, secret=secret
    )
    row = _binding(identifier)
    order_id, store_id, credential_id = (
        row.order_id,
        row.restaurant_id,
        row.credential_id,
    )
    tokens = credentials.for_existing_payment(credential_id, store_id)
    # Sin transacción abierta durante la consulta de red. Los IDs proceden del
    # vínculo persistido e inmutable; el request no selecciona credenciales.
    db.session.rollback()
    try:
        response = requests.get(
            "https://api.mercadopago.com/v1/payments/" + data_id,
            headers={"Authorization": "Bearer " + tokens.access_token},
            timeout=(5, 20),
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise MPConnectError("No se pudo verificar el pago")
        payload = response.json()
    except (requests.RequestException, ValueError):
        raise MPConnectError("Consulta del pago no disponible") from None
    try:
        normalized, _, digest = normalize(payload)
        metadata = payload.get("metadata")
        if (
            normalized["id"] != data_id
            or normalized["order_id"] != str(order_id)
            or not isinstance(metadata, dict)
            or metadata.get("velzia_checkout_id") != identifier
        ):
            raise PaymentError("El recurso no pertenece al checkout persistido")
        # El ID de entrega del cuerpo no forma parte de la firma. La versión
        # oficial normalizada determina la deduplicación y no puede ser elegida
        # por quien envía el aviso. Nuevos estados producen versiones distintas.
        preference_id, proof = resolve(identifier, payload, tokens)
        return record_verified_event(
            credential_id, "mp-payment:" + digest, payload, preference_id=preference_id,
            preference_proof=proof,
        )
    except PaymentError:
        raise MPConnectError(
            "Pago pendiente de conciliación; no confirmar la entrega"
        ) from None
