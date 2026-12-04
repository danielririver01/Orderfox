"""Entrada compatible para la prueba de tema; Control usa excepciones sintéticas."""
from tests.browser.control_exceptions_server import app

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5099, use_reloader=False, debug=False)
