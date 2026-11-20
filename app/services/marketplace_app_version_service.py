"""Versiones de las apps móviles (VLZ-53 [1.6], decisión M6).

El backend expone la versión mínima soportada por cada app. Si el teléfono
trae una vieja, la app muestra «actualiza para seguir»: así una versión nueva
del backend nunca rompe a la app vieja sin este mecanismo
(`ARQUITECTURA-MOVIL.md`, M6).

El versionado semántico es **independiente por app** (M6): Comercios puede ir
en 1.4 mientras Repartidores estrena la 1.0. Toda la política vive aquí y en
`settings.MOBILE_APP_VERSIONS`; las apps solo piden y pintan.

Falla abierto a propósito: una versión mal configurada **no** puede bloquear
el arranque de una app que todavía funciona.
"""
from __future__ import annotations

import re

from flask import current_app

# Apps reconocidas. Ninguna otra consulta es válida.
APP_KEYS = ('clientes', 'comercios', 'repartidores')

# '1', '1.2' o '1.2.3', con sufijo opcional ('1.2.3-beta.1', '1.2.3+42').
_VERSION_RE = re.compile(r'^(\d+)(?:\.(\d+))?(?:\.(\d+))?([-+].*)?$')


class AppVersionError(ValueError):
    """Entrada inválida; la vista la traduce en 400 con su `error_code`."""

    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


def _split_version(value):
    """`(núcleo, es_prerrelease)` o `None` si la versión no es válida.

    Solo el guion marca pre-lanzamiento (semver): `+build` es metadata y no
    ordena, así que `1.0.0+42` equivale a `1.0.0`.
    """
    if not isinstance(value, str):
        return None
    match = _VERSION_RE.match(value.strip())
    if not match:
        return None
    core = tuple(int(part or 0) for part in match.groups()[:3])
    suffix = match.group(4)
    return core, bool(suffix) and suffix.startswith('-')


def parse_version(value):
    """`'1.2.3'` → `(1, 2, 3)`. Devuelve `None` si no es una versión válida."""
    split = _split_version(value)
    return None if split is None else split[0]


def compare_versions(left, right):
    """`-1` / `0` / `1` según `left` <, == o > `right`; `None` si alguna falla."""
    a, b = _split_version(left), _split_version(right)
    if a is None or b is None:
        return None
    (a_core, a_pre), (b_core, b_pre) = a, b
    if a_core != b_core:
        return -1 if a_core < b_core else 1
    # Mismo núcleo: un pre-lanzamiento va antes de la versión final (semver).
    if a_pre != b_pre:
        return -1 if a_pre else 1
    return 0


def _policy(app_key):
    """Política configurada para una app ya validada (nunca `None`)."""
    return (current_app.config.get('MOBILE_APP_VERSIONS') or {}).get(app_key) or {}


def app_version_status(app_key, installed_version):
    """Estado de actualización de `app_key` con la versión instalada.

    `update_required` bloquea el arranque (por debajo de la mínima);
    `update_available` solo avisa (por debajo de la última publicada).
    """
    if app_key not in APP_KEYS:
        raise AppVersionError(f'App desconocida: {app_key or "(vacía)"}', 'UNKNOWN_APP')
    if not installed_version or parse_version(installed_version) is None:
        raise AppVersionError(
            'version es requerida y debe ser un número como 1.0.0', 'INVALID_VERSION')

    policy = _policy(app_key)
    min_version = policy.get('min_version') or '1.0.0'
    latest_version = policy.get('latest_version') or min_version
    # Configuración inconsistente (mínima > última): la última nunca puede
    # quedar por debajo de la mínima, o la app pediría actualizar a algo peor.
    if compare_versions(latest_version, min_version) == -1:
        latest_version = min_version

    # `compare_versions` devuelve None con una versión mal configurada y
    # `None == -1` es False: se queda en «sin actualización forzada».
    return {
        'app': app_key,
        'installed_version': installed_version,
        'min_version': min_version,
        'latest_version': latest_version,
        'update_required': compare_versions(installed_version, min_version) == -1,
        'update_available': compare_versions(installed_version, latest_version) == -1,
        'store_url': policy.get('store_url') or None,
    }
