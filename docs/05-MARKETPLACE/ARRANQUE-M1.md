# [1.1] Arranque M1 — PostGIS y tablas nuevas (VLZ-48)

**Estado: en progreso, no listo para producción.** Primera tajada en la rama de sesión;
no se ejecutó ningún comando sobre Oracle ni se dispone de una BD espejo. La aprobación
para llegar a `main` y el paso 0 operativo son independientes de escribir el código.

## Qué se construyó

- `9f0e1d2c3b4a` une dos cabezas Alembic existentes sin cambiar el esquema. M1
  `2f01a1b2c3d4` exige que `postgis` y `pg_trgm` estén **ya instaladas en la base**;
  falla antes de crear tablas si falta alguna. Nunca instala ni borra extensiones.
- Añade `delivery_zones` con `geometry(Polygon,4326)` e índice GiST, categorías y su
  puente con restaurantes, y `push_devices`. No altera `restaurants`, `orders` ni
  otra tabla viva. Una zona define promesa, no una frontera de checkout.
- `push_devices` guarda tipo e id del actor, plataforma y token único. Es una
  referencia polimórfica provisional: aún no existen las tablas de todos los actores,
  por lo que **no es FK**. La futura API debe comprobar identidad, propiedad y
  reasignación del dispositivo y no exponer ni registrar tokens en logs.
- GeoAlchemy2 es dependencia explícita. El tipo de geometría usa texto **solo en
  SQLite de la suite heredada**, que no prueba semántica espacial ni reemplaza PostGIS.
- `scripts/marketplace/test_m1_postgis.py` prueba guard, upgrade, consulta espacial,
  GiST, preservación del esquema y registro de restaurante, downgrade y re-upgrade;
  exige una base vacía desechable con nombre terminado en `_m1_test`. El CI la crea
  separada y usa `postgis/postgis:14-3.4`. No sustituye la prueba en una BD espejo.

## Paso 0 operativo — pendiente, antes de autorizar despliegue

**No ejecutar en producción sin ventana, respaldo recuperable comprobado y autorización.**
El despliegue actual ejecuta `flask db upgrade`: si faltan extensiones, M1 abortará y
puede impedir el arranque. Preparar y comprobar todo antes de siquiera fusionar.

1. En Oracle, con operador autorizado, identificar versión de PostgreSQL, la base
   correcta, permisos, espacio y versión PostGIS compatible. Respaldar y **comprobar
   restauración**; no anotar credenciales ni datos de clientes en el repo o Linear.
2. Consultar en la base objetivo:
   ```sql
   SELECT version();
   SELECT name, default_version, installed_version FROM pg_available_extensions
   WHERE name IN ('postgis', 'pg_trgm');
   SELECT extname, extversion FROM pg_extension WHERE extname IN ('postgis', 'pg_trgm');
   ```
3. Si los paquetes no están disponibles, instalar PostGIS compatible mediante el
   procedimiento aprobado para ese servidor. Con permisos adecuados, instalar cada
   extensión ausente **fuera de Alembic** en esa base (`CREATE EXTENSION IF NOT EXISTS
   postgis;` y `CREATE EXTENSION IF NOT EXISTS pg_trgm;`), y volver a verificar.
4. Restaurar una copia de producción en **una BD espejo aislada**, con acceso limitado
   y datos protegidos, extensiones equivalentes y versión de PostgreSQL compatible.
   Probar `flask db upgrade`, `flask db downgrade 9f0e1d2c3b4a` y de nuevo
   `flask db upgrade`; contrastar tablas y datos existentes, consultas espaciales,
   aplicación SaaS y tiempos. Registrar resultados sin información sensible.
5. El downgrade **elimina las cuatro tablas y sus datos**; respaldar sus datos si ya
   se usaron. No elimina extensiones. No ejecutar contra producción como prueba.
   Resolver discrepancias y obtener autorización explícita antes de desplegar.

## Verificación de desarrollo

La prueba automatizada solo utiliza una BD vacía desechable con extensión instalable:

```sh
# Crear la BD vacía por separado; no usar una copia de producción.
POSTGIS_TEST_DATABASE_URL=postgresql://USUARIO:CLAVE@HOST:5432/orderfox_m1_test \
  python scripts/marketplace/test_m1_postgis.py
```

La suite general se ejecuta con las variables de prueba de CI, usando SQLite. La prueba
PostGIS y la validación en Oracle/espejo quedan pendientes hasta ejecutarse en esos
entornos. No marcar VLZ-48 como Done hasta completar sus criterios de aceptación.

Evidencia local del 2026-10-29: suite SaaS **816 pruebas aprobadas** con las variables
ficticias de Clerk de CI; sintaxis Python y generación SQL offline de M1 correctas.
No había PostgreSQL/PostGIS disponible en el entorno, así que la prueba PostGIS
preparada para CI **aún no se ha ejecutado aquí**. Además `pip-audit --strict` informa
dos vulnerabilidades en la dependencia preexistente `filelock==3.20.3`
(CVE-2026-112909 y CVE-2026-112910): la puerta de seguridad CI puede fallar y hay que
resolverlo por separado, sin declarar esta tarea terminada.

La unión de cabezas no cambia tablas por sí misma; si un entorno aún tiene migraciones
anteriores pendientes, Alembic también las aplicará antes de M1. Hay que revisar el
estado y el plan de migración de la BD espejo y de Oracle, no asumir que solo corre M1.
