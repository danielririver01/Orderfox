"""VLZ-57 [1.7]: carrito de una sola tienda — validación y totales del servidor.

Reglas fijas (TARIFAS-V1 / VLZ-104):
  * Los totales SIEMPRE los calcula el servidor: el body del cliente aporta
    únicamente `product_id`, `quantity` y `modifier_ids`. Cualquier precio
    enviado por el cliente se ignora.
  * El umbral de domicilio gratis ($40.000) se evalúa SOLO sobre productos.
  * Comisión y liquidación son de [2.3]: aquí no se calculan (quedan NULL).
  * Servicio de v1 sin cargo por servicio (`service_fee = 0`).

Cotizar no crea pedido: este módulo solo valida y arma el bloque de totales.
"""
from dataclasses import dataclass, field

from app.models import CustomerAddress, DeliveryZone, Modifier, Product
from app.services.marketplace_delivery_context import (
    DeliveryContextError,
    address_coordinates,
    parse_coordinates,
    resolve_delivery_quote,
    resolve_pricing,
)
from app.services.marketplace_discovery_service import is_open_now

# Domicilio gratis desde este monto en PRODUCTOS (inclusive).
FREE_DELIVERY_THRESHOLD = 40000
MAX_CART_LINES = 50
MAX_LINE_QUANTITY = 99
SERVICE_FEE = 0
CURRENCY = 'COP'


class CartError(Exception):
    """Falla de negocio del carrito con su traducción HTTP.

    `status` y `code` son los que la API del marketplace devuelve al cliente
    (ver la tabla de errores del handoff VLZ-57 §4.1).
    """

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass(frozen=True)
class CartLine:
    """Línea ya valorizada con el catálogo del servidor."""

    product_id: int
    name: str
    unit_price: int          # precio del producto + modificadores, por unidad
    quantity: int
    modifiers: tuple = field(default_factory=tuple)
    subtotal: int = 0

    def to_dict(self):
        return {
            'product_id': self.product_id,
            'name': self.name,
            'unit_price': self.unit_price,
            'quantity': self.quantity,
            'modifiers': [dict(modifier) for modifier in self.modifiers],
            'subtotal': self.subtotal,
        }


def _prices(value):
    return f'${value:,}'.replace(',', '.')


def _product_id_of(raw):
    product_id = raw.get('product_id')
    # `bool` es subclase de `int`: se rechaza explícitamente.
    if isinstance(product_id, bool) or not isinstance(product_id, int) or product_id <= 0:
        return None
    return product_id


def _quantity_of(raw):
    quantity = raw.get('quantity', 1)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        return None
    if not 1 <= quantity <= MAX_LINE_QUANTITY:
        return None
    return quantity


def _modifier_ids_of(raw):
    """Lista ordenada de IDs de modificador, o None si el formato no sirve."""
    modifier_ids = raw.get('modifier_ids') or []
    if not isinstance(modifier_ids, list):
        return None
    if any(isinstance(m, bool) or not isinstance(m, int) for m in modifier_ids):
        return None
    if len(set(modifier_ids)) != len(modifier_ids):
        return None  # repetir el mismo modificador inflaría el precio a ciegas
    return sorted(modifier_ids)


def validate_and_price(store, items):
    """Valida el carrito y lo valoriza con el catálogo de la tienda.

    Devuelve `(lines, subtotal, error)`. `error` es un `CartError` con el
    `code` de la tabla de errores, o `None` si todo está correcto.
    """
    if not isinstance(items, list) or not items:
        return None, 0, CartError('CART_EMPTY', 'El carrito está vacío')
    if len(items) > MAX_CART_LINES:
        return None, 0, CartError(
            'CART_TOO_LARGE', f'Máximo {MAX_CART_LINES} líneas por pedido')

    parsed = []
    seen = set()
    for raw in items:
        if not isinstance(raw, dict):
            return None, 0, CartError('INVALID_ITEM', 'Cada línea debe ser un objeto')
        product_id = _product_id_of(raw)
        if product_id is None:
            return None, 0, CartError('INVALID_ITEM', 'product_id inválido')
        quantity = _quantity_of(raw)
        if quantity is None:
            return None, 0, CartError(
                'INVALID_ITEM', f'quantity debe ser un entero entre 1 y {MAX_LINE_QUANTITY}')
        modifier_ids = _modifier_ids_of(raw)
        if modifier_ids is None:
            return None, 0, CartError('INVALID_MODIFIER', 'modifier_ids inválidos')
        signature = (product_id, tuple(modifier_ids))
        if signature in seen:
            return None, 0, CartError(
                'INVALID_ITEM', 'Línea duplicada: suma la cantidad en una sola línea')
        seen.add(signature)
        parsed.append((product_id, quantity, modifier_ids))

    products = {
        product.id: product
        for product in Product.query.filter(
            Product.id.in_({product_id for product_id, _, _ in parsed})).all()
    }
    wanted_modifier_ids = {mid for _, _, mids in parsed for mid in mids}
    modifiers = {
        modifier.id: modifier
        for modifier in (Modifier.query.filter(Modifier.id.in_(wanted_modifier_ids)).all()
                         if wanted_modifier_ids else [])
    }

    lines = []
    subtotal = 0
    for product_id, quantity, modifier_ids in parsed:
        product = products.get(product_id)
        if product is None or not product.is_active:
            return None, 0, CartError('INVALID_ITEM', 'Producto no disponible')
        if product.restaurant_id != store.id:
            return None, 0, CartError(
                'CART_STORE_MISMATCH', 'Solo puedes pedir de una tienda a la vez')
        # Agotado no es lo mismo que inactivo: el cliente lo ve en el menú, pero
        # hoy no se puede pedir. Se rechaza antes de valorizar la línea.
        if product.is_sold_out:
            return None, 0, CartError('INVALID_ITEM', f'{product.name} está agotado')

        unit_price = product.price
        line_modifiers = []
        for modifier_id in modifier_ids:
            modifier = modifiers.get(modifier_id)
            if modifier is None or not modifier.is_active or modifier.product_id != product.id:
                return None, 0, CartError(
                    'INVALID_MODIFIER', f'Modificador no disponible para {product.name}')
            unit_price += modifier.extra_price
            line_modifiers.append(
                {'id': modifier.id, 'name': modifier.name, 'price': modifier.extra_price})

        line_subtotal = unit_price * quantity
        subtotal += line_subtotal
        lines.append(CartLine(
            product_id=product.id, name=product.name, unit_price=unit_price,
            quantity=quantity, modifiers=tuple(line_modifiers), subtotal=line_subtotal))

    return lines, subtotal, None


def apply_delivery_rules(subtotal, quote, *, threshold=FREE_DELIVERY_THRESHOLD):
    """Bloque de domicilio: congela la cotización y aplica el umbral de $40.000.

    El umbral mira únicamente el subtotal de PRODUCTOS: si la tienda está en
    zona extendida, el domicilio también es gratis desde el umbral.
    """
    quoted_delivery_fee = quote['delivery_fee']
    free_delivery = subtotal >= threshold
    block = {
        'zone': quote['zone'],
        'distance_km': quote['distance_km'],
        'eta_min': quote['eta_min'],
        'quoted_delivery_fee': quoted_delivery_fee,
        'charged_delivery_fee': 0 if free_delivery else quoted_delivery_fee,
        'free_delivery': free_delivery,
        'free_delivery_threshold': threshold,
    }
    if 'pricing_version' in quote:
        block['pricing_version'] = quote['pricing_version']
    return block


def _delivery_coordinates(customer, delivery):
    """(lat, lng) de entrega: `address_id` del cliente tiene prioridad."""
    address_id = delivery.get('address_id')
    if address_id is not None:
        address = CustomerAddress.query.filter_by(
            id=address_id, customer_id=customer.id).first()
        if address is None:
            raise CartError('ADDRESS_NOT_FOUND', 'Dirección no encontrada', 404)
        coordinates = address_coordinates(address)
        if coordinates is None:
            raise CartError(
                'INVALID_COORDINATES', 'La dirección no tiene ubicación válida', 422)
        return coordinates
    if delivery.get('lat') is None or delivery.get('lng') is None:
        raise CartError('DELIVERY_REQUIRED', 'Indica una dirección o coordenadas de entrega')
    try:
        return parse_coordinates(delivery.get('lat'), delivery.get('lng'))
    except DeliveryContextError:
        raise CartError('INVALID_COORDINATES', 'Coordenadas inválidas') from None


def _minimum_order(store):
    """`min_order` de la zona activa de la tienda, o None si no lo define."""
    if store.zone_id is None:
        return None
    zone = DeliveryZone.query.filter(
        DeliveryZone.id == store.zone_id,
        DeliveryZone.is_active.is_(True),
    ).first()
    return zone.min_order if zone is not None else None


def build_quote(store, customer, payload):
    """Cotización completa del carrito sin crear pedido.

    Devuelve `(data, error)`. `data` sigue el contrato de la API (§4.1) y
    `error` es un `CartError` o `None`.
    """
    if not (store.marketplace_enabled and store.marketplace_status == 'approved'):
        return None, CartError('STORE_NOT_FOUND', 'Tienda no encontrada', 404)
    if not is_open_now(store):
        return None, CartError('STORE_CLOSED', 'La tienda está cerrada en este momento', 409)

    payload = payload if isinstance(payload, dict) else {}
    lines, subtotal, error = validate_and_price(store, payload.get('items'))
    if error is not None:
        return None, error

    delivery = payload.get('delivery')
    if not isinstance(delivery, dict):
        return None, CartError('DELIVERY_REQUIRED', 'Indica una dirección o coordenadas de entrega')
    try:
        lat, lng = _delivery_coordinates(customer, delivery)
    except CartError as exc:
        return None, exc

    try:
        pricing = resolve_pricing(store)
    except DeliveryContextError as exc:
        return None, CartError(exc.code, exc.message, exc.status)
    minimum = pricing['minimum_products_cop'] if pricing else _minimum_order(store)
    if minimum is not None and subtotal < minimum:
        return None, CartError(
            'MIN_ORDER_NOT_MET', f'El pedido mínimo de la tienda es {_prices(minimum)}')

    try:
        quote = resolve_delivery_quote(store, lat, lng, pricing=pricing)
    except DeliveryContextError as exc:
        return None, CartError(exc.code, exc.message, exc.status)

    delivery_block = apply_delivery_rules(subtotal, quote, threshold=(
        pricing['free_delivery_threshold_cop'] if pricing else FREE_DELIVERY_THRESHOLD))
    total = subtotal + delivery_block['charged_delivery_fee'] + SERVICE_FEE
    return {
        'store': {'id': store.id, 'name': store.name, 'is_open': True},
        'items': [line.to_dict() for line in lines],
        'subtotal': subtotal,
        'delivery': delivery_block,
        'service_fee': SERVICE_FEE,
        'total': total,
        'currency': CURRENCY,
    }, None
