"""La extracción preserva cabeceras existentes y protege URLs OAuth."""
from flask import Blueprint, Flask

from app.security_headers import apply_security_headers


def test_common_headers_and_connect_privacy():
    app = Flask('headers-only')
    app.after_request(apply_security_headers)
    app.add_url_rule('/plain', view_func=lambda: {'ok': True})
    parent = Blueprint('api_marketplace', __name__)
    child = Blueprint('marketplace_mp_connect', __name__)
    child.add_url_rule('/oauth', view_func=lambda: {'ok': True})
    parent.register_blueprint(child)
    app.register_blueprint(parent)
    with app.test_client() as client:
        plain = client.get('/plain')
        oauth = client.get('/oauth')
        assert plain.headers['Referrer-Policy'] == 'strict-origin-when-cross-origin'
        assert 'no-cache, no-store' in plain.headers['Cache-Control']
        assert oauth.headers['Referrer-Policy'] == 'no-referrer'
        assert oauth.headers['Cache-Control'] == 'no-store'
        for key in ('Content-Security-Policy', 'Strict-Transport-Security', 'X-Frame-Options',
                    'Permissions-Policy', 'X-Content-Type-Options', 'X-XSS-Protection'):
            assert plain.headers[key] == oauth.headers[key]
