"""Pruebas de metadata; las pruebas espaciales reales viven en scripts/marketplace."""
import pytest
from sqlalchemy.exc import IntegrityError
from app.models import DeliveryZone, MarketplaceCategory, PushDevice, RestaurantMarketplaceCategory


def test_m1_category_bridge_and_devices(db, sample_restaurant):
    category = MarketplaceCategory(name='Comida', slug='comida')
    db.session.add(category)
    db.session.flush()
    db.session.add(RestaurantMarketplaceCategory(restaurant_id=sample_restaurant.id, category_id=category.id))
    db.session.add(PushDevice(actor_type='merchant', actor_id=sample_restaurant.id, token='test-token', platform='android'))
    db.session.commit()
    assert db.session.get(RestaurantMarketplaceCategory, (sample_restaurant.id, category.id)) is not None
    db.session.add(PushDevice(actor_type='courier', actor_id=1, token='test-token', platform='ios'))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_m1_rejects_negative_fee(db):
    db.session.add(DeliveryZone(city='Riosucio', name='Prueba', polygon='not spatial in sqlite', base_fee=-1))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
