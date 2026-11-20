"""M2 (VLZ-49): metadata de clientes, direcciones y horarios.

Pruebas de modelo sobre SQLite (la suite legacy usa sqlite); las columnas
espaciales y sus indices GiST se verifican contra PostgreSQL real en CI.
Las tablas nuevas son aditivas: ningun contrato del SaaS cambia (regla D6).
"""
from datetime import time

import pytest
from sqlalchemy.exc import IntegrityError
from app.models import BusinessHour, Customer, CustomerAddress


def test_m2_customer_minimal(db):
    customer = Customer(name='Ana', phone='3001234567')
    db.session.add(customer)
    db.session.commit()
    assert customer.id is not None
    assert customer.is_active is True


def test_m2_customer_requires_name_and_phone(db):
    db.session.add(Customer(name=None, phone='3001234567'))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_m2_address_zone_null_es_cobertura_extendida(db):
    customer = Customer(name='Ana', phone='3001234567')
    db.session.add(customer)
    db.session.flush()
    # zone_id NULL no bloquea: representa cobertura extendida, no rechazo.
    address = CustomerAddress(customer_id=customer.id, label='Casa', address='Cra 1 # 2-3',
                              location='not spatial in sqlite', zone_id=None)
    db.session.add(address)
    db.session.commit()
    assert address.zone_id is None


def test_m2_business_hours_requiere_horario(db, sample_restaurant):
    hour = BusinessHour(restaurant_id=sample_restaurant.id, weekday=1,
                        opens_at=time(8, 0), closes_at=time(22, 0))
    db.session.add(hour)
    db.session.commit()
    assert hour.id is not None


def test_m2_operator_role_sin_restaurante(db):
    from app.models import User
    op = User(username='op1', email='op1@velzia.co', password='x', role='operator', restaurant_id=None)
    db.session.add(op)
    db.session.commit()
    assert op.role == 'operator'


def test_m2_operator_no_puede_tener_restaurante(db, sample_restaurant):
    from app.models import User
    with pytest.raises(ValueError, match='restaurant_id NULL'):
        User(username='op2', email='op2@velzia.co', password='x', role='operator',
             restaurant_id=sample_restaurant.id)


def test_m2_rol_invalido_rechazado(db):
    from app.models import User
    with pytest.raises(ValueError, match='role inválido'):
        User(username='op3', email='op3@velzia.co', password='x', role='superadmin')


def test_m2_business_hours_weekday_fuera_de_rango(db, sample_restaurant):
    hour = BusinessHour(restaurant_id=sample_restaurant.id, weekday=7,
                        opens_at=time(8, 0), closes_at=time(22, 0))
    db.session.add(hour)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_m2_business_hours_24h_permitido(db, sample_restaurant):
    # Edge case: opens == closes = abierto 24 horas.
    hour = BusinessHour(restaurant_id=sample_restaurant.id, weekday=6,
                        opens_at=time(0, 0), closes_at=time(0, 0))
    db.session.add(hour)
    db.session.commit()
    assert hour.id is not None


def test_m2_idempotency_marketplace_documented():
    # El índice parcial uq_orders_marketplace_idempotency vive solo en
    # PostgreSQL; en SQLite (tests) documentamos la resolución del conflicto:
    # el canal marketplace usa (customer_id, idempotency_key) y no compite
    # con uq_orders_restaurant_idempotency del canal QR.
    from app.models.orders import Order
    cols = {c.name for c in Order.__table__.columns}
    assert {'channel', 'customer_id', 'idempotency_key'} <= cols
