"""
Configuración de logging de la app.

`settings.py` declara `LOG_LEVEL` y `LOG_FORMAT` (=`json` por defecto) y
`.env.example` los documenta. Hasta ahora `LOG_FORMAT` se leía pero **nunca se
aplicaba** (C-07 / VLZ-17): los logs reales eran texto plano con el formato de
`logging.basicConfig`.

Aquí se aplica de verdad:

- `LOG_FORMAT=json` → una línea JSON por registro (`ts`, `level`, `logger`,
  `message`, y `exc_info` cuando hay traza). Es lo que espera un colector.
- cualquier otro valor (`text`, `plain`, …) → el formato de texto clásico.

`configure_logging` no usa `force=True` a propósito: si el proceso ya configuró
handlers (p. ej. gunicorn), se respeta esa configuración.
"""
import json
import logging
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    """Formatea cada registro como una línea JSON."""

    def format(self, record):
        payload = {
            'ts': datetime.fromtimestamp(
                record.created, tz=timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if record.exc_info:
            payload['exc_info'] = self.formatException(record.exc_info)
        if record.stack_info:
            payload['stack_info'] = self.formatStack(record.stack_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(app):
    """Aplica LOG_LEVEL y LOG_FORMAT al logger raíz (una sola vez)."""
    log_level = getattr(
        logging, str(app.config.get('LOG_LEVEL', 'INFO')).upper(), logging.INFO)

    handlers = None
    log_format = str(app.config.get('LOG_FORMAT') or 'text').strip().lower()
    if log_format == 'json':
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        handlers = [handler]

    logging.basicConfig(level=log_level, handlers=handlers)
    app.logger.setLevel(log_level)
    return log_format
