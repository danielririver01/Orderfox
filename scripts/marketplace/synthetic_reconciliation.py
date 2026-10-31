"""Clasificador de juguete para el ensayo M1; NO usar con datos ni pagos reales.

Solo compara estructuras en memoria con identificadores ficticios. No consulta un
proveedor, no reenvía webhooks ni crea/actualiza pedidos o pagos. Las categorías
son señales para revisión humana, no decisiones financieras ni un procedimiento
operativo de reconciliación.
"""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class FakePayment:
    payment_id: str
    order_id: str
    amount: int
    status: str


def _fake_id(value):
    if not isinstance(value, str) or not value.startswith('fake-'):
        raise ValueError('Este ejercicio solo admite identificadores ficticios')


def compare_synthetic(orders, recorded, observations):
    """Clasifica evidencia inventada; nunca corrige ni decide sobre dinero real.

    orders: {id: total}, recorded: {id_pago: (id_pedido, importe)}.
    observations: lista de FakePayment inventados, posibles duplicados incluidos.
    Ninguna categoría implica permiso para ejecutar una acción automática.
    """
    for order_id in orders:
        _fake_id(order_id)
    for payment_id, (order_id, _) in recorded.items():
        _fake_id(payment_id)
        _fake_id(order_id)
    groups = defaultdict(set)
    for obs in observations:
        _fake_id(obs.payment_id)
        _fake_id(obs.order_id)
        groups[obs.payment_id].add(obs)

    findings = {}
    for payment_id in sorted(set(recorded) | set(groups)):
        evidence = groups.get(payment_id, set())
        if not evidence:
            findings[payment_id] = 'sin_evidencia_externa'
        elif len(evidence) != 1:
            findings[payment_id] = 'evidencia_conflictiva'
        else:
            obs = next(iter(evidence))
            if obs.status != 'approved':
                findings[payment_id] = 'estado_no_confirmado'
            elif obs.order_id not in orders:
                findings[payment_id] = 'pedido_ausente'
            elif orders[obs.order_id] != obs.amount:
                findings[payment_id] = 'importe_no_coincide'
            elif payment_id not in recorded:
                findings[payment_id] = 'pago_ausente'
            elif recorded[payment_id] != (obs.order_id, obs.amount):
                findings[payment_id] = 'registro_no_coincide'
            else:
                findings[payment_id] = 'coincide_en_ejercicio'
    return findings
