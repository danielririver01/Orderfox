# Carga local del contorno v0 y tarifas v1

Daniel aprobó la base v0 y continuar el 7 de diciembre de 2026. Se mantiene
producción sin autorización y GO sin cambios.

## Resultado comprobado

- Destino verificado antes de escribir: PostgreSQL `orderfox`, loopback, puerto5432.
  El PostgreSQL de otra aplicación en5433 no se usó.
- Copia privada previa: `.pytest_cache/before-pilot-20261207T150638Z.dump`,
  180314 bytes, SHA-256 `b1ef963a3ca809fbdc2c253584b1b182ffece0912cfd9951fc1d8afd81851b13`.
  Contiene datos locales: no versionarla, publicarla ni incluirla en Linear.
- Migración acotada `bc81e2f3a4b5 → cd92f3a4b5c6 → de03a4b5c6d7`.
- Versión nueva `v1-zona-v0`, configuración1, zona3 inactiva; categoría real7
  `supermercados`; dos tarifas y dos comisiones inmutables. No vigencia de comisiones
  ni publicaciones; no reasignaciones de comercios.
- Hash canónico del manifiesto:
  `7e8367ef76d851b45ac348d8a8197e599e08d660d8b3a2f6543b829150fa7aae`.
- Segundo intento devuelve `created=false` con los mismos identificadores.
  Conexión independiente comprueba igualdad espacial del contorno, precios exactos,
  comisiones12/10%, ausencia de vigencia y cero publicaciones.
- Simulación sobre datos persistidos: 2001m, compra$10000, domicilio$5700,
  total$15700; oferta al repartidor$5700 sin descuento.

[Recibo estructurado](carga-local-v0-2026-12-07.json).

## Herramienta y límites

`scripts/marketplace/local_pilot.py` rechaza hosts externos, otras bases/puertos,
drivers alternativos y parámetros URL que podrían sustituir el destino. Comprueba
la identidad devuelta por el servidor y revisiones exactas; no tiene opción de
publicación ni usa `create_app`, scheduler, correo o proveedores.

La BD no tenía operadores. Se creó una identidad técnica marcada LOCAL ONLY,
sin restaurante ni Clerk, con contraseña aleatoria inmediatamente descartada.
No se promovió ninguna cuenta existente ni se entregaron credenciales. Se conserva
para atribución de la preparación; no usarla como operador humano o en producción.

Reproducción explícita (solo local):

```powershell
./.venv/Scripts/python.exe -m scripts.marketplace.local_pilot
./.venv/Scripts/python.exe -m scripts.marketplace.local_pilot --stage --create-local-actor --supermarket-category-id 7
```

No ejecutar versiones antiguas de scripts con un head distinto. No ejecutar el
colector de Google: sus50 consultas autorizadas ya se consumieron.

## Evidencia

Pruebas primero: guardas fallaron por módulo inexistente; carga real falló por
manifiesto aún inexistente. Después: 67 pruebas específicas de carga/preflight/
estudio aprobadas, 19 de adaptador Truora y 35 PostgreSQL/PostGIS (11,92s).
La integración aislada publica **solo dentro del contenedor desechable** una copia
con actores/comercio/rutas sintéticos y geometría/precios reales: antes devuelve503,
después cotiza$5000 dentro/$6500 fuera y conserva la versión en el pedido de$29000.
Esto no publica la zona local ni llama a Google. Contenedor propio eliminado.

Logs: `.pytest_cache/approved-pilot-unit.log`,
`.pytest_cache/approved-pilot-final-postgresql/postgresql.log`;
suite general ampliada: **1601 aprobadas**, 288,79s, en
`.pytest_cache/approved-pilot-truora-full.log`. Ruff/sintaxis correctos.

VLZ-77 sigue In Progress por la puesta operativa pendiente. La carga en datos y el
consumo están demostrados; accesos y decisiones de publicación no se simulan como
aprobados. Las entrevistas de VLZ-75 refinan la v0, sin dependencia circular.
