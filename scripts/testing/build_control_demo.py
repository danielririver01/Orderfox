"""Generar la demostración local de Control a partir de su interfaz real."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / 'docs/05-MARKETPLACE/control-demo'


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    html = (ROOT / 'app/template/marketplace-control/index.html').read_text(encoding='utf8')
    html = html.replace('  <meta name="control-api-token" content="{{ api_token }}">\n', '')
    html = html.replace("{{ url_for('static', filename='marketplace-control/control.css') }}",
                        '../../../app/static/marketplace-control/control.css')
    html = html.replace("{{ url_for('static', filename='marketplace-control/exception-cards.css') }}",
                        '../../../app/static/marketplace-control/exception-cards.css')
    html = html.replace('<script type="module" src="{{ url_for(\'static\', filename=\'marketplace-control/control.js\') }}"></script>',
                        '<link rel="stylesheet" href="demo.css">\n  <script src="demo.js" defer></script>')
    html = html.replace('<body>', '<body>\n  <div class="demo-banner" role="status">DEMOSTRACIÓN · Datos ficticios · Los cambios solo duran mientras esta página está abierta.</div>')
    html = html.replace('<title>Excepciones · Velzia Control</title>', '<title>Demo interactiva · Velzia Control</title>')
    assert '{{' not in html and 'type="module"' not in html
    (TARGET / 'index.html').write_text(html, encoding='utf8')
    source = (ROOT / 'app/static/marketplace-control/control.js').read_text(encoding='utf8')
    first, source = source.split('\n', 1)
    assert first == "import { loadDocument, request } from './control-api.js';"
    source = source.replace('El comercio quedará aprobado y publicado en marketplace.',
                            'Simulación: el comercio quedaría aprobado. No se publicará ningún comercio real.')
    source = source.replace('Decisión guardada.', 'Simulación local completada.')
    source = source.replace("mime === 'image/png' ? 'png' : 'jpg'", "mime === 'image/png' ? 'png' : mime === 'image/svg+xml' ? 'svg' : 'jpg'")
    fixture = (TARGET / 'fixture.js').read_text(encoding='utf8')
    (TARGET / 'demo.js').write_text('// Generado por scripts/testing/build_control_demo.py.\n' + fixture + '\n' + source, encoding='utf8')
    print('Demo local lista: docs/05-MARKETPLACE/control-demo/index.html')


if __name__ == '__main__':
    main()
