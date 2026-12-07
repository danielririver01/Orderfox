"""VLZ-61 [2.3]: comisión congelada y `marketplace_fee` del marketplace.

Al confirmar un pedido se congela la regla publicada aplicable
(restaurante > categoría > global), su porcentaje, la comisión en pesos y la
bolsa de incentivos. El `marketplace_fee` que retiene Velzia es la comisión
más el domicilio cobrado al cliente; si el domicilio es gratis, solo la
comisión.

Este módulo no mueve dinero, no llama a ningún proveedor y no crea pagos.
Las tarifas viven en datos: cambiar una regla exige una versión nueva y jamás
reescribe un pedido ya confirmado (TARIFAS-V1 §7).
"""
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from sqlalchemy import or_

from app.models import (
    CommissionRule,
    MarketplaceOperatingVersion,
    RestaurantMarketplaceCategory,
    db,
)

# El alcance más específico gana; el global es el respaldo obligatorio.
PRECEDENCE = ('restaurant', 'marketplace_category', 'global')


class CommissionError(ValueError):
    """La regla aplicable falta, es ambigua o el snapshot no cuadra."""


def _cop(value):
    """Pesos enteros sin pérdida: redondeo comercial a la unidad."""
    try:
        return int(Decimal(str(value)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    except (InvalidOperation, TypeError, ValueError):
        raise CommissionError('Monto inválido para la comisión') from None


def _amount(value, field):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise CommissionError(f'{field} debe ser un entero no negativo')
    return value


def _rule_snapshot(rule, configuration):
    return {'rule_id': rule.id, 'rule_version': rule.version, 'scope': rule.scope,
            'scope_id': rule.scope_id, 'percent': rule.percent, 'min_fee': rule.min_fee,
            'configuration_id': configuration.id, 'city': configuration.city,
            'manifest_sha256': configuration.manifest_sha256}


def resolve_rule(configuration_id, store_id, *, category_ids=None, at=None):
    """Regla vigente de mayor precedencia dentro de una configuración publicada.

    Falla cerrado si dos reglas del mismo alcance chocan o si dos categorías
    del comercio tienen porcentajes distintos: no se elige "la primera".
    """
    if isinstance(configuration_id, bool) or not isinstance(configuration_id, int):
        raise CommissionError('Configuración de precios inválida')
    if isinstance(store_id, bool) or not isinstance(store_id, int):
        raise CommissionError('Comercio inválido')
    configuration = db.session.get(MarketplaceOperatingVersion, configuration_id)
    if configuration is None:
        raise CommissionError('La configuración de precios no existe')
    moment = at or datetime.now(timezone.utc)
    rules = CommissionRule.query.filter(
        CommissionRule.configuration_id == configuration_id,
        or_(CommissionRule.valid_from.is_(None), CommissionRule.valid_from <= moment),
        or_(CommissionRule.valid_to.is_(None), CommissionRule.valid_to > moment),
    ).all()
    if category_ids is None:
        category_ids = {row.category_id for row in RestaurantMarketplaceCategory.query.filter_by(
            restaurant_id=store_id).all()}
    category_ids = {int(category_id) for category_id in category_ids}

    restaurant = [rule for rule in rules if rule.scope == 'restaurant' and rule.scope_id == store_id]
    if len(restaurant) > 1:
        raise CommissionError('Hay más de una regla de comisión vigente para el comercio')
    if restaurant:
        return _rule_snapshot(restaurant[0], configuration)

    category = [rule for rule in rules
                if rule.scope == 'marketplace_category' and rule.scope_id in category_ids]
    if len({str(rule.percent) for rule in category}) > 1:
        raise CommissionError('Las categorías del comercio tienen comisiones distintas')
    if category:
        return _rule_snapshot(category[0], configuration)

    global_rules = [rule for rule in rules if rule.scope == 'global' and rule.scope_id is None]
    if len(global_rules) != 1:
        raise CommissionError('Falta la comisión global aplicable')
    return _rule_snapshot(global_rules[0], configuration)


def compute_snapshot(*, products_cop, delivery_charged_cop, rule, incentive_percent):
    """Congela comisión, bolsa y `marketplace_fee` en pesos enteros.

    La comisión se calcula solo sobre productos. El domicilio cobrado al
    cliente se suma al fee para que Velzia lo reciba y pueda pagar al
    repartidor; el comercio nunca paga el domicilio.
    """
    products = _amount(products_cop, 'products_cop')
    delivery = _amount(delivery_charged_cop, 'delivery_charged_cop')
    incentive_percent = _amount(incentive_percent, 'incentive_percent')
    if products <= 0:
        raise CommissionError('La comisión requiere productos con valor')
    if incentive_percent > 100:
        raise CommissionError('El porcentaje de incentivos no puede superar 100')
    percent = Decimal(str(rule['percent']))
    if not Decimal(0) <= percent <= Decimal(100):
        raise CommissionError('Porcentaje de comisión fuera de rango')
    commission = _cop(Decimal(products) * percent / Decimal(100))
    fee = commission + delivery
    if fee >= products + delivery:
        raise CommissionError('El marketplace_fee no puede cubrir el total cobrado')
    incentive = _cop(Decimal(commission) * Decimal(incentive_percent) / Decimal(100))
    return {'configuration_id': rule['configuration_id'], 'rule_id': rule['rule_id'],
            'rule_version': rule['rule_version'], 'scope': rule['scope'],
            'scope_id': rule['scope_id'], 'commission_percent': str(percent),
            'commission_amount': commission, 'delivery_charged_cop': delivery,
            'marketplace_fee': fee, 'incentive_percent': incentive_percent,
            'incentive_amount': incentive}


def snapshot_for_quote(store, quote):
    """Snapshot de la cotización, o None si no trae una versión publicada.

    Una tienda fuera del piloto conserva la comisión NULL; una cotización con
    versión publicada pero sin regla aplicable falla cerrado.
    """
    delivery = quote.get('delivery') if isinstance(quote, dict) else None
    delivery = delivery if isinstance(delivery, dict) else {}
    version = delivery.get('pricing_version')
    if not version:
        return None
    configuration_id = version.get('configuration_id')
    configuration = (db.session.get(MarketplaceOperatingVersion, configuration_id)
                    if isinstance(configuration_id, int) and not isinstance(configuration_id, bool) else None)
    if configuration is None:
        raise CommissionError('La versión de precios de la cotización no existe')
    rule = resolve_rule(configuration.id, store.id)
    return compute_snapshot(products_cop=quote.get('subtotal'),
                            delivery_charged_cop=delivery.get('charged_delivery_fee'),
                            rule=rule,
                            incentive_percent=configuration.incentive_percent_of_commission)


def apply_snapshot(order, snapshot):
    """Fija el snapshot en el pedido sin tocar importes ya confirmados."""
    if snapshot is None:
        return order
    order.commission_percent = Decimal(snapshot['commission_percent'])
    order.commission_amount = snapshot['commission_amount']
    return order
