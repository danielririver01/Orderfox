"""Marketplace open-now uses Bogota time and handles overnight schedules."""
from datetime import datetime, time
from zoneinfo import ZoneInfo

from app.models import BusinessHour, Restaurant, db
from app.services.marketplace_discovery_service import is_open_now


def test_overnight_hours_remain_open_after_midnight(db, sample_restaurant):
    restaurant = sample_restaurant
    # Sunday 22:00 -> Monday 02:00; on Monday at 01:00 the Sunday schedule applies.
    db.session.add(BusinessHour(
        restaurant_id=restaurant.id, weekday=6,
        opens_at=time(22), closes_at=time(2),
    ))
    db.session.commit()
    now = datetime(2026, 11, 2, 1, 0, tzinfo=ZoneInfo('America/Bogota'))
    assert is_open_now(restaurant, now=now) is True


def test_overnight_hours_close_at_end_boundary(db, sample_restaurant):
    restaurant = sample_restaurant
    db.session.add(BusinessHour(
        restaurant_id=restaurant.id, weekday=6,
        opens_at=time(22), closes_at=time(2),
    ))
    db.session.commit()
    now = datetime(2026, 11, 2, 2, 0, tzinfo=ZoneInfo('America/Bogota'))
    assert is_open_now(restaurant, now=now) is False
