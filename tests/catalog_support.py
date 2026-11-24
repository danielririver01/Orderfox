"""Fixtures reutilizadas y observador ORM independiente para la Misión 04."""
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import pytest
from flask import session
from flask_jwt_extended import create_access_token
from flask_wtf.csrf import generate_csrf
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, Modifier, Product, Restaurant, User

MODELS = {'category': Category, 'product': Product, 'modifier': Modifier}


@dataclass
class Catalog:
    app: object
    db: object
    client: object
    teams: dict
    headers: dict = field(default_factory=dict)
    employees: dict = field(default_factory=dict)

    def observe(self, team=None):
        # Otra Session, sin identity map ni autoflush de la sesión de la ruta.
        # SQLite comparte conexión física: no es una prueba de concurrencia PG.
        with Session(self.db.engine, autoflush=False) as observer:
            result = {}
            for name, model in MODELS.items():
                statement = select(model.__table__).order_by(model.id)
                if team:
                    statement = statement.where(model.restaurant_id == self.teams[team]['store'])
                result[name] = [dict(row) for row in observer.execute(statement).mappings()]
            return result

    def employee(self, role):
        if role not in self.employees:
            from app.services.employee_service import EmployeeService
            store = self.db.session.get(Restaurant, self.teams['a']['store'])
            employee = EmployeeService.create_employee(store, 'Synthetic ' + role, role, '3847')
            self.employees[role] = employee.id
        return self.employees[role]

    def authorize(self, actor='owner', transport='session', team='a', claims=None):
        with self.client.session_transaction() as cookie:
            cookie.clear()
        with self.app.test_request_context('/'):
            csrf = generate_csrf()
            raw = session['csrf_token']
        with self.client.session_transaction() as cookie:
            cookie['csrf_token'] = raw
        self.headers = {'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': csrf}
        if actor == 'anonymous':
            return
        user_id = self.teams[team]['owner'] if actor == 'owner' else self.employee(actor)
        if transport == 'jwt':
            self.headers['Authorization'] = 'Bearer ' + create_access_token(
                identity=str(user_id), additional_claims=claims or {})
        else:
            with self.client.session_transaction() as cookie:
                cookie['user_id' if actor == 'owner' else 'employee_id'] = user_id
                if actor != 'owner':
                    cookie['employee_login'] = True

    def request(self, case, target='a', payload=None):
        ids = self.teams[target]
        data = case.payload if payload is None else payload
        data = {k: v.format_map(ids) if isinstance(v, str) else v for k, v in data.items()}
        return self.client.open(case.path.format_map(ids), method=case.method, headers=self.headers,
                                **{'json' if case.json else 'data': data})

    def expect_rejected(self, response, status, before):
        after = self.observe()
        changes = {}
        for model in MODELS:
            left, right = ({r['id']: r for r in state[model]} for state in (before, after))
            for identity in left.keys() | right.keys():
                if left.get(identity) != right.get(identity):
                    changes[f'{model}:{identity}'] = {'before': left.get(identity), 'after': right.get(identity)}
        assert response.status_code == status and not changes, (
            f'{response.request.method} {response.request.path}: '
            f'Expected HTTP {status} and unchanged persisted catalog; actual HTTP {response.status_code}; '
            f'response={response.get_data(as_text=True)[:400]}; '
            'persisted_changes=' + json.dumps(changes, default=str, ensure_ascii=True)
        )

    def expect_success(self, case, before):
        after = self.observe('a')
        if not case.mutation:
            assert self.observe() == before
            return
        name = case.name
        kind = name.split('_')[0]
        rows = after[kind]
        if name.endswith('_create'):
            row = next(row for row in rows if row['name'] == case.payload['name'])
            assert row['restaurant_id'] == self.teams['a']['store']
            if kind == 'product':
                assert row['price'] == 17000 and row['category_id'] == self.teams['a']['category']
            if kind == 'modifier':
                assert row['extra_price'] == 700 and row['product_id'] == self.teams['a']['product']
            return
        identity = self.teams['a']['empty' if name == 'category_delete' else kind]
        row = next((r for r in rows if r['id'] == identity), None)
        if name.endswith('_delete'):
            assert row is None
        elif name.endswith('_edit'):
            assert row['name'] == case.payload['name']
            if kind == 'product':
                assert row['price'] == 17000
        elif name.endswith('_reorder'):
            assert row['sort_order'] == 2
        elif name.endswith('_sold_out'):
            assert row['is_sold_out'] is True
        else:
            assert row['is_active'] is False


@pytest.fixture
def catalog(app, db, client, sample_restaurant, sample_user, sample_category, sample_product, monkeypatch):
    from app.extensions import limiter
    from app.services.auto_photo_service import AutoPhotoService
    limiter.reset()
    # Solo se neutraliza el trabajo externo de fotos; no permisos ni catálogo.
    monkeypatch.setattr(AutoPhotoService, 'enqueue', lambda *a, **k: None)
    sample_restaurant.plan_type = 'elite'
    sample_user.role = 'owner'
    teams = {}
    for key in ('a', 'b'):
        if key == 'a':
            store, owner, category, product = sample_restaurant, sample_user, sample_category, sample_product
        else:
            store = Restaurant(name='Synthetic B', slug='synthetic-catalog-b', whatsapp_phone='3000000000',
                               plan_type='elite', is_active=True, is_open=True,
                               subscription_expires_at=datetime.now(timezone.utc) + timedelta(days=30))
            db.session.add(store)
            db.session.flush()
            owner = User(restaurant_id=store.id, username='Synthetic owner B', email='catalog-b@example.test',
                         password=sample_user.password, role='owner')
            category = Category(restaurant_id=store.id, name='Temporary', sort_order=1, is_active=True)
            db.session.add_all([owner, category])
            db.session.flush()
            product = Product(restaurant_id=store.id, category_id=category.id, name='Temporary',
                              price=12000, is_active=True)
            db.session.add(product)
            db.session.flush()
        category.name = 'PUBLIC-CATEGORY-' + key.upper()
        product.name = 'PUBLIC-PRODUCT-' + key.upper()
        hidden_category = Category(restaurant_id=store.id, name='PRIVATE-CATEGORY-' + key.upper(),
                                   sort_order=3, is_active=False)
        empty = Category(restaurant_id=store.id, name='EMPTY-' + key.upper(), sort_order=4, is_active=True)
        hidden = Product(restaurant_id=store.id, category_id=category.id, name='PRIVATE-PRODUCT-' + key.upper(),
                         price=99000, is_active=False)
        modifier = Modifier(restaurant_id=store.id, product_id=product.id,
                            name='PUBLIC-EXTRA-' + key.upper(), extra_price=500, is_active=True)
        db.session.add_all([hidden_category, empty, hidden, modifier])
        db.session.flush()
        teams[key] = dict(store=store.id, owner=owner.id, category=category.id, product=product.id,
                          hidden=hidden.id, hidden_category=hidden_category.id, empty=empty.id,
                          modifier=modifier.id, slug=store.slug)
    db.session.commit()
    yield Catalog(app, db, client, teams)
    limiter.reset()
