"""VLZ-61 [2.3]: preferencia de pago al comercio con `marketplace_fee` congelado.

Construye y valida el payload de Checkout Pro a partir del pedido confirmado.
No llama a Mercado Pago, no crea preferencias reales ni persiste pagos: la
creación y las tablas `payments`/`payment_events`/`ledger_entries` llegan en
VLZ-59 [2.4], con webhook idempotente y libro inmutable.
"""
from urllib.parse import urlsplit

CURRENCY = 'COP'
MAX_TITLE = 256
_DELIVERY_TITLE = 'Domicilio'
_LOOPBACK = {'localhost', '127.0.0.1', '::1'}


class PreferenceError(ValueError):
    """El pedido no puede convertirse en una preferencia cobrable."""


def _url(value, field):
    parts = urlsplit(value or '')
    if not parts.netloc or parts.username or parts.password or parts.fragment:
        raise PreferenceError(f'{field} debe ser una URL sin credenciales ni fragmento')
    if parts.scheme == 'https' or (parts.scheme == 'http' and parts.hostname in _LOOPBACK):
        return value
    raise PreferenceError(f'{field} debe ser HTTPS (HTTP solo en loopback de desarrollo)')


def _frozen_commission(order):
    if order.commission_percent is None or order.commission_amount is None:
        raise PreferenceError('El pedido no tiene la comisión congelada')
    fee = order.commission_amount
    if isinstance(fee, bool) or not isinstance(fee, int) or fee <= 0:
        raise PreferenceError('Comisión inválida para el cobro')
    return fee


def build_preference(order, items, *, back_urls, notification_url=None,
                     statement_descriptor='VELZIA'):
    """Payload de preferencia al comercio; el fee se retiene para Velzia.

    Invariantes: canal marketplace, propina y servicio en cero (v1), el fee
    no cubre el total y las líneas suman exactamente `order.total`.
    """
    if order.channel != 'marketplace':
        raise PreferenceError('La preferencia solo aplica a pedidos del marketplace')
    if order.tip not in (None, 0) or order.service_fee not in (None, 0):
        raise PreferenceError('La propina y el cargo por servicio no aplican en la v1')
    commission = _frozen_commission(order)
    delivery = order.delivery_fee or 0
    if isinstance(delivery, bool) or not isinstance(delivery, int) or delivery < 0:
        raise PreferenceError('Domicilio inválido en el pedido')
    total = order.total
    if isinstance(total, bool) or not isinstance(total, int) or total <= 0:
        raise PreferenceError('Total del pedido inválido')
    fee = commission + delivery
    if fee >= total:
        raise PreferenceError('El marketplace_fee no puede cubrir el total del pedido')

    lines, products_total = [], 0
    for item in items:
        price, quantity = item.product_price, item.quantity
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise PreferenceError('Precio de ítem inválido')
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise PreferenceError('Cantidad de ítem inválida')
        subtotal = price * quantity
        if item.subtotal not in (None, subtotal):
            raise PreferenceError('El subtotal del ítem no coincide con su precio')
        lines.append({'title': (item.product_name or 'Ítem')[:MAX_TITLE],
                      'quantity': quantity, 'unit_price': price, 'currency_id': CURRENCY})
        products_total += subtotal
    if delivery:
        lines.append({'title': _DELIVERY_TITLE, 'quantity': 1,
                      'unit_price': delivery, 'currency_id': CURRENCY})
    if not lines or products_total + delivery != total:
        raise PreferenceError('Las líneas de la preferencia no suman el total del pedido')

    snapshot = (order.delivery_address_snapshot or {}).get('commission') or {}
    payload = {
        'items': lines,
        'marketplace_fee': fee,
        'external_reference': str(order.id),
        'statement_descriptor': statement_descriptor,
        'binary_mode': True,
        'back_urls': {key: _url(value, f'back_urls.{key}') for key, value in back_urls.items()},
        'metadata': {'order_id': order.id,
                     'configuration_id': snapshot.get('configuration_id'),
                     'commission_rule_id': snapshot.get('rule_id'),
                     'delivery_charged_cop': delivery},
    }
    if 'success' in payload['back_urls']:
        payload['auto_return'] = 'approved'
    if notification_url is not None:
        payload['notification_url'] = _url(notification_url, 'notification_url')
    return payload
