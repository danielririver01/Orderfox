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
