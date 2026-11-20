"""VLZ-50 · [1.3] Identidad de actores — `mobile_sync` extendido (cliente → JWT).

Cubre la aceptación de la tarea:
  * el login de cliente devuelve un JWT funcional,
  * un token inválido → 401,
  * el dashboard web y su sesión quedan intactos (el JWT de usuario del panel
    sigue resolviendo `User`; el del cliente jamás lo hace).
"""
from unittest import mock

from flask_jwt_extended import create_access_token

from app.models import Customer
from app.utils.jwt_auth import (
    get_current_customer_jwt,
    get_current_user_jwt,
    resolve_user_from_identity,
)


def _post_sync(client, **payload):
    payload.setdefault('clerk_token', 'clerk-token-ok')
    return client.post('/api/auth/mobile-sync', json=payload)


# ── Cliente (actor=customer) ──────────────────────────────────────────────


def test_primer_login_del_cliente_crea_cliente_y_jwt(app, client, db):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_cliente_1',
    ):
        res = _post_sync(
            client,
            actor='customer',
            name='María Gómez',
            phone='+573001112233',
            email='maria@ejemplo.com',
        )

    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['actor'] == 'customer'
    assert data['created'] is True
    assert data['access_token']
    assert data['refresh_token']
    assert data['customer']['name'] == 'María Gómez'

    customer = Customer.query.filter_by(clerk_id='clerk_cliente_1').one()
    assert customer.is_active is True
    assert customer.email == 'maria@ejemplo.com'


def test_login_repetido_reutiliza_la_misma_fila(app, client, db):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_cliente_1',
    ):
        first = _post_sync(client, actor='customer', name='María', phone='+573001112233')
        second = _post_sync(client, actor='customer', name='María Otra Vez', phone='+573009999999')

    assert first.status_code == 200 and second.status_code == 200
    assert first.get_json()['data']['created'] is True
    assert second.get_json()['data']['created'] is False
    assert Customer.query.filter_by(clerk_id='clerk_cliente_1').count() == 1


def test_primer_login_sin_nombre_o_telefono_no_crea_nada(app, client, db):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_cliente_2',
    ):
        res = _post_sync(client, actor='customer', name='Solo Nombre')

    assert res.status_code == 400
    body = res.get_json()
    assert body['success'] is False
    assert body['error'] == 'MISSING_REGISTRATION_DATA'
    assert Customer.query.filter_by(clerk_id='clerk_cliente_2').count() == 0


def test_cliente_inactivo_no_recibe_token(app, client, db):
    db.session.add(
        Customer(clerk_id='clerk_bloqueado', name='Bloqueado', phone='+573000000001', is_active=False)
    )
    db.session.commit()

    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_bloqueado',
    ):
        res = _post_sync(client, actor='customer', name='X', phone='+573000000001')

    assert res.status_code == 403
    assert res.get_json()['error'] == 'CUSTOMER_DISABLED'


# ── Comercio (flujo histórico, regla D6) ──────────────────────────────────


def test_flujo_del_comercio_no_cambia(app, client, db, sample_user):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value=sample_user.clerk_id,
    ):
        res = _post_sync(client, actor='merchant')

    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['actor'] == 'user'
    assert data['user']['id'] == sample_user.id
    assert data['user']['restaurant_id'] == sample_user.restaurant_id
    assert 'customer' not in data


def test_flujo_historico_sin_actor_sigue_funcionando(app, client, db, sample_user):
    """El contrato previo (sin `actor`) no cambia: mismo 200 y mismas claves."""
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value=sample_user.clerk_id,
    ):
        res = _post_sync(client)

    assert res.status_code == 200
    data = res.get_json()['data']
    assert {'access_token', 'refresh_token', 'user'} <= set(data)


def test_clerk_desconocido_sigue_dando_404(app, client, db):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_nadie',
    ):
        res = _post_sync(client)

    assert res.status_code == 404


def test_cliente_registrado_recibe_su_jwt_aunque_no_lleve_actor(app, client, db):
    db.session.add(Customer(clerk_id='clerk_cliente_3', name='Ana', phone='+573002223344'))
    db.session.commit()

    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_cliente_3',
    ):
        res = _post_sync(client)

    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['actor'] == 'customer'
    assert data['customer']['name'] == 'Ana'


# ── Rechazos ──────────────────────────────────────────────────────────────


def test_token_de_clerk_invalido_da_401(app, client, db):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value=None,
    ):
        customer_res = _post_sync(client, actor='customer', name='Ana', phone='+573002223344')
        merchant_res = _post_sync(client, actor='merchant')

    assert customer_res.status_code == 401
    assert merchant_res.status_code == 401
    assert Customer.query.count() == 0


def test_sin_clerk_token_da_400(app, client, db):
    res = client.post('/api/auth/mobile-sync', json={'actor': 'customer'})
    assert res.status_code == 400


def test_actor_desconocido_da_400(app, client, db):
    with mock.patch(
        'app.routes.api_auth.TokenService.verify_clerk_jwt',
        return_value='clerk_x',
    ):
        res = _post_sync(client, actor='repartidor', name='Ana', phone='+573002223344')

    assert res.status_code == 400
    assert res.get_json()['error'] == 'actor_invalido'


# ── Aislamiento entre actores (la regla de oro) ───────────────────────────


def test_el_jwt_del_cliente_nunca_resuelve_como_usuario(app, db):
    customer = Customer(clerk_id='clerk_cliente_4', name='Ana', phone='+573002223344')
    db.session.add(customer)
    db.session.commit()

    with app.test_request_context('/'):
        token = create_access_token(
            identity=f'customer:{customer.id}',
            additional_claims={'actor': 'customer', 'customer_id': customer.id},
        )

    with app.test_request_context('/', environ_base={'HTTP_AUTHORIZATION': f'Bearer {token}'}):
        # Un token de cliente NO resuelve como usuario del panel…
        assert get_current_user_jwt() is None
        # …pero sí como el cliente que es.
        fetched = get_current_customer_jwt()
        assert fetched is not None and fetched.id == customer.id
        assert resolve_user_from_identity(f'customer:{customer.id}') is None


def test_el_jwt_del_usuario_del_panel_sigue_resolviendo(app, db, sample_user):
    with app.test_request_context('/'):
        token = create_access_token(identity=str(sample_user.id), additional_claims={'actor': 'user'})

    with app.test_request_context('/', environ_base={'HTTP_AUTHORIZATION': f'Bearer {token}'}):
        user = get_current_user_jwt()
        assert user is not None and user.id == sample_user.id
        assert get_current_customer_jwt() is None


def test_resolve_user_from_identity_aisla_actores(db, sample_user):
    assert resolve_user_from_identity(str(sample_user.id)).id == sample_user.id
    assert resolve_user_from_identity(f'customer:{sample_user.id}') is None
    assert resolve_user_from_identity(None) is None
    assert resolve_user_from_identity('') is None


def test_token_de_cliente_en_endpoint_del_panel_no_da_500(app, client, db):
    """Un cliente no puede operar el panel: 401 controlado, jamás un 500."""
    customer = Customer(clerk_id='clerk_cliente_5', name='Ana', phone='+573002223344')
    db.session.add(customer)
    db.session.commit()

    with app.test_request_context('/'):
        token = create_access_token(
            identity=f'customer:{customer.id}',
            additional_claims={'actor': 'customer', 'customer_id': customer.id},
        )

    res = client.post(
        '/api/auth/payment/initiate',
        json={'plan_type': 'emprendedor'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert res.status_code == 401
    assert res.get_json()['success'] is False
