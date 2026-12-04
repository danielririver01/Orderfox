"""La consola usa sesión del operador y no comparte apariencia con el SaaS."""
from flask_jwt_extended import decode_token

from app.models import User

URL = '/api/v1/marketplace/operator/control'


def _login(client, actor):
    with client.session_transaction() as session:
        session['user_id'] = actor.id


def test_control_shell_never_exposes_credentials_to_anonymous_or_owner(client, sample_user):
    assert client.get(URL).status_code == 401
    _login(client, sample_user)
    response = client.get(URL)
    assert response.status_code == 403
    assert b'control-api-token' not in response.data


def test_control_operator_shell_uses_private_short_lived_api_session(client, app, db):
    import re
    operator = User(username='control-operator', email='control@example.test', password='hash', role='operator')
    db.session.add(operator)
    db.session.commit()
    _login(client, operator)
    response = client.get(URL)
    assert response.status_code == 200
    assert 'no-store' in response.headers['Cache-Control']
    text = response.get_data(as_text=True)
    # La política global de cabeceras se conserva; el documento restringe el referrer.
    assert '<meta name="referrer" content="no-referrer">' in text
    assert 'marketplace-control/control.css' in text
    assert 'marketplace-control/control.js' in text
    assert 'Café La Esquina' not in text  # No comercios ficticios en la consola real.
    token = re.search(r'name="control-api-token" content="([^"]+)"', text).group(1)
    with app.app_context():
        claims = decode_token(token)
    assert claims['sub'] == str(operator.id)
    assert claims['exp'] - claims['iat'] <= 900
    headers = {'Authorization': 'Bearer ' + token}
    assert client.get('/api/v1/marketplace/operator/dossiers', headers=headers).status_code == 200
