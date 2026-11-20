"""VLZ-53 [1.6]: versión mínima soportada por app móvil (decisión M6)."""
import pytest

from app.services import marketplace_app_version_service as app_versions


@pytest.fixture
def mobile_versions(app):
    """Sobrescribe la política de versiones y la restaura (app session-scoped)."""
    original = app.config.get('MOBILE_APP_VERSIONS')

    def apply(policy):
        app.config['MOBILE_APP_VERSIONS'] = policy

    yield apply
    app.config['MOBILE_APP_VERSIONS'] = original


def _policy(**overrides):
    base = {key: {'min_version': '1.0.0', 'latest_version': '1.0.0', 'store_url': None}
            for key in app_versions.APP_KEYS}
    base.update(overrides)
    return base


# ── Comparación de versiones ───────────────────────────────────────────────

@pytest.mark.parametrize('left,right,expected', [
    ('1.0.0', '1.0.0', 0),
    ('1.0.0', '1.0.1', -1),
    ('1.0.1', '1.0.0', 1),
    ('1.9.0', '1.10.0', -1),      # numérico, no lexicográfico
    ('2.0.0', '1.9.9', 1),
    ('1.2', '1.2.0', 0),          # el componente ausente vale 0
    ('1.0.0-beta.1', '1.0.0', -1),
    ('1.0.0+42', '1.0.0', 0),     # metadata de build no ordena
])
def test_compare_versions(left, right, expected):
    assert app_versions.compare_versions(left, right) == expected


@pytest.mark.parametrize('bad', ['', 'abc', '1.2.x', 'v1.0.0', None, 10, '1..2'])
def test_parse_version_rechaza_basura(bad):
    assert app_versions.parse_version(bad) is None


# ── Endpoint ───────────────────────────────────────────────────────────────

def test_version_actual_no_exige_actualizacion(client, mobile_versions):
    mobile_versions(_policy())
    resp = client.get('/api/v1/marketplace/app-version?app=clientes&version=1.0.0')
    assert resp.status_code == 200
    data = resp.get_json()['data']
    assert data['app'] == 'clientes'
    assert data['installed_version'] == '1.0.0'
    assert data['min_version'] == '1.0.0'
    assert data['latest_version'] == '1.0.0'
    assert data['update_required'] is False
    assert data['update_available'] is False
    assert data['store_url'] is None


def test_version_vieja_debajo_de_la_minima_se_bloquea(client, mobile_versions):
    mobile_versions(_policy(clientes={'min_version': '1.2.0', 'latest_version': '1.3.0',
                                      'store_url': None}))
    resp = client.get('/api/v1/marketplace/app-version?app=clientes&version=1.0.0')
    data = resp.get_json()['data']
    assert data['update_required'] is True
    assert data['update_available'] is True


def test_version_intermedia_solo_avisa(client, mobile_versions):
    """Entre la mínima y la última: no bloquea, pero ofrece actualizar."""
    mobile_versions(_policy(clientes={'min_version': '1.1.0', 'latest_version': '1.4.0',
                                      'store_url': None}))
    resp = client.get('/api/v1/marketplace/app-version?app=clientes&version=1.2.0')
    data = resp.get_json()['data']
    assert data['update_required'] is False
    assert data['update_available'] is True


def test_version_igual_a_la_ultima(client, mobile_versions):
    mobile_versions(_policy(clientes={'min_version': '1.0.0', 'latest_version': '1.5.0',
                                      'store_url': None}))
    resp = client.get('/api/v1/marketplace/app-version?app=clientes&version=1.5.0')
    data = resp.get_json()['data']
    assert data['update_required'] is False
    assert data['update_available'] is False


def test_store_url_se_devuelve_cuando_hay_tienda(client, mobile_versions):
    mobile_versions(_policy(clientes={'min_version': '1.0.0', 'latest_version': '1.0.0',
                                      'store_url': 'https://play.google.com/store'}))
    resp = client.get('/api/v1/marketplace/app-version?app=clientes&version=1.0.0')
    assert resp.get_json()['data']['store_url'] == 'https://play.google.com/store'


def test_versiones_independientes_por_app(client, mobile_versions):
    """M6: Comercios puede ir en 1.4 mientras Repartidores estrena la 1.0."""
    mobile_versions(_policy(
        clientes={'min_version': '2.0.0', 'latest_version': '2.0.0', 'store_url': None},
        comercios={'min_version': '1.4.0', 'latest_version': '1.4.0', 'store_url': None},
        repartidores={'min_version': '1.0.0', 'latest_version': '1.0.0', 'store_url': None},
    ))
    url = '/api/v1/marketplace/app-version?version=1.0.0&app={}'
    assert client.get(url.format('clientes')).get_json()['data']['update_required'] is True
    assert client.get(url.format('comercios')).get_json()['data']['update_required'] is True
    assert client.get(url.format('repartidores')).get_json()['data']['update_required'] is False


def test_app_desconocida(client):
    resp = client.get('/api/v1/marketplace/app-version?app=web&version=1.0.0')
    assert resp.status_code == 400
    body = resp.get_json()
    assert body['success'] is False
    assert body['error_code'] == 'UNKNOWN_APP'


def test_app_faltante(client):
    resp = client.get('/api/v1/marketplace/app-version?version=1.0.0')
    assert resp.status_code == 400
    assert resp.get_json()['error_code'] == 'UNKNOWN_APP'


def test_version_faltante(client):
    resp = client.get('/api/v1/marketplace/app-version?app=clientes')
    assert resp.status_code == 400
    assert resp.get_json()['error_code'] == 'INVALID_VERSION'


@pytest.mark.parametrize('bad', ['abc', '1.2.x', 'v1.0.0', '..'])
def test_version_invalida(client, bad):
    resp = client.get(f'/api/v1/marketplace/app-version?app=clientes&version={bad}')
    assert resp.status_code == 400
    assert resp.get_json()['error_code'] == 'INVALID_VERSION'


def test_consulta_es_publica_sin_token(client, mobile_versions):
    """La app la hace al arrancar, antes de tener sesión: no puede exigir JWT."""
    mobile_versions(_policy())
    assert client.get('/api/v1/marketplace/app-version?app=clientes&version=1.0.0').status_code == 200
    # Contraste: un endpoint sí protegido sigue exigiendo credenciales.
    assert client.get('/api/v1/marketplace/orders').status_code == 401


# ── Política defectuosa: falla abierto ─────────────────────────────────────

def test_minima_mayor_que_la_ultima_se_normaliza(client, mobile_versions):
    """Nunca se pide «actualizar» a algo por debajo de la mínima soportada."""
    mobile_versions(_policy(clientes={'min_version': '2.0.0', 'latest_version': '1.5.0',
                                      'store_url': None}))
    data = client.get('/api/v1/marketplace/app-version?app=clientes&version=2.0.0').get_json()['data']
    assert data['latest_version'] == '2.0.0'
    assert data['update_required'] is False
    assert data['update_available'] is False


def test_minima_mal_configurada_no_bloquea_el_arranque(client, mobile_versions):
    """Falla abierto: un typo en la configuración no puede inmovilizar la app."""
    mobile_versions(_policy(clientes={'min_version': 'oops', 'latest_version': 'oops',
                                      'store_url': None}))
    data = client.get('/api/v1/marketplace/app-version?app=clientes&version=1.0.0').get_json()['data']
    assert data['update_required'] is False
    assert data['update_available'] is False


def test_politica_ausente_usa_la_minima_por_defecto(client, mobile_versions):
    """Sin configuración se aplica la mínima 1.0.0: bloquea 0.x, no 1.0.0."""
    mobile_versions({})
    url = '/api/v1/marketplace/app-version?app=clientes&version={}'
    old = client.get(url.format('0.9.0')).get_json()['data']
    assert old['min_version'] == '1.0.0'
    assert old['update_required'] is True
    current = client.get(url.format('1.0.0')).get_json()['data']
    assert current['update_required'] is False
    assert current['update_available'] is False

# ── Contrato ───────────────────────────────────────────────────────────────

def test_endpoint_documentado_en_openapi(client):
    paths = client.get('/api/v1/marketplace/openapi.json').get_json()['paths']
    assert '/app-version' in paths
    operation = paths['/app-version']['get']
    assert operation['operationId'] == 'getMarketplaceAppVersion'
    names = {p['name'] for p in operation['parameters']}
    assert names == {'app', 'version'}


def test_esquema_app_version_en_openapi(client):
    schemas = client.get('/api/v1/marketplace/openapi.json').get_json()['components']['schemas']
    props = schemas['AppVersionResponse']['properties']['data']['properties']
    assert {'app', 'installed_version', 'min_version', 'latest_version',
            'update_required', 'update_available', 'store_url'} <= set(props)
