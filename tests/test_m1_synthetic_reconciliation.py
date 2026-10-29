"""Pruebas del ejemplo didáctico; no prueban una conciliación de pagos real."""
import pytest

from scripts.marketplace.synthetic_reconciliation import FakePayment, compare_synthetic


def payment(payment_id='fake-p1', order_id='fake-o1', amount=12500, status='approved'):
    return FakePayment(payment_id, order_id, amount, status)


def test_coincidencia_y_reenvio_identico_no_duplican_el_hallazgo():
    p = payment()
    assert compare_synthetic({'fake-o1': 12500}, {'fake-p1': ('fake-o1', 12500)}, [p, p]) == {
        'fake-p1': 'coincide_en_ejercicio'
    }


def test_pago_posterior_y_pedido_posterior_ausentes_requieren_revision():
    orders = {'fake-o1': 12500}
    events = [payment(), payment('fake-p2', 'fake-o2', 8000)]
    assert compare_synthetic(orders, {}, events) == {
        'fake-p1': 'pago_ausente', 'fake-p2': 'pedido_ausente'
    }
    assert orders == {'fake-o1': 12500}  # No restaura ni modifica datos.


def test_evidencia_conflictiva_no_se_toma_como_pago_aprobado():
    assert compare_synthetic({'fake-o1': 12500}, {}, [payment(), payment(status='pending')]) == {
        'fake-p1': 'evidencia_conflictiva'
    }


@pytest.mark.parametrize('state', ['pending', 'rejected', 'unknown', ''])
def test_estado_no_aprobado_no_se_considera_conciliado(state):
    assert compare_synthetic({'fake-o1': 12500}, {}, [payment(status=state)]) == {
        'fake-p1': 'estado_no_confirmado'
    }


def test_importe_registro_y_ausencia_de_evidencia_se_senalan():
    orders = {'fake-o1': 12500}
    recorded = {'fake-p1': ('fake-o1', 999), 'fake-p2': ('fake-o1', 12500)}
    result = compare_synthetic(orders, recorded, [payment(), payment('fake-p3', amount=100)])
    assert result == {'fake-p1': 'registro_no_coincide', 'fake-p2': 'sin_evidencia_externa',
                      'fake-p3': 'importe_no_coincide'}


@pytest.mark.parametrize('orders, recorded, observations', [
    ({'order-real': 1}, {}, []),
    ({}, {'payment-real': ('fake-o1', 1)}, []),
    ({}, {'fake-p1': ('order-real', 1)}, []),
    ({}, {}, [FakePayment('payment-real', 'fake-o1', 1, 'approved')]),
    ({}, {}, [FakePayment('fake-p1', 'order-real', 1, 'approved')]),
])
def test_rechaza_identificadores_sin_marca_ficticia(orders, recorded, observations):
    with pytest.raises(ValueError):
        compare_synthetic(orders, recorded, observations)
