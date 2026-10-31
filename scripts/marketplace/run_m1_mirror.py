"""Ensayo M1 en espejo temporalmente deshabilitado por seguridad (VLZ-48).

La versión anterior aceptaba una URL sin comprobar que la conexión llegara al
contenedor previsto. Podía ejecutar migraciones destructivas en otra base.
Antes de habilitar un reemplazo se debe demostrar aislamiento, restauración
sin fallos silenciosos, protección de datos y limpieza en todos los casos.
"""

import sys


def main():
    print(
        'Ensayo M1 deshabilitado por seguridad. No se ha conectado a ninguna '
        'base ni se ha ejecutado ningún comando. Consulte ARRANQUE-M1.md.',
        file=sys.stderr,
    )
    return 1


if __name__ == '__main__':
    sys.exit(main())
