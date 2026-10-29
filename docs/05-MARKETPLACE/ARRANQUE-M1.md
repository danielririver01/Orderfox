# [1.1] Arranque M1 — PostGIS y tablas nuevas (VLZ-48)

**Estado: en progreso, no listo para producción.** Primera tajada en la rama de sesión;
no se ejecutó ningún comando sobre Oracle ni se dispone de una BD espejo. La aprobación
para llegar a `main` y el paso 0 operativo son independientes de escribir el código.

## Qué se construyó

- `9f0e1d2c3b4a` une las ramas declaradas en el grafo Alembic sin cambiar el esquema.
  `f6a7b8c9d0e1` es antecesor de `e1f2a3b4c5d6`, no una cabeza independiente
  pendiente en ese estado; ver [RUTA-MIGRACION-M1.md](RUTA-MIGRACION-M1.md). M1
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

### Repetición con la imagen PostGIS

La imagen `postgis/postgis:14-3.4` inicializa PostGIS y otras extensiones en la
base indicada por `POSTGRES_DB`. No usar esa base inicial para el script: requiere
una BD vacía sin `postgis` ni `pg_trgm` para probar el guard. En el contenedor
**desechable y verificado**, crear otra base a partir de `template0`, por ejemplo:

```powershell
# Solo dentro del contenedor de prueba; usar un nombre nuevo que termine en _m1_test.
docker exec orderfox-postgis-m1 createdb -U postgres -T template0 orderfox_repeat_m1_test
# Configurar POSTGIS_TEST_DATABASE_URL apuntando a esa nueva base, con las credenciales
# locales de prueba, y ejecutar el script anterior desde el repositorio.
```

No hace falta retirar extensiones ni esquemas con `CASCADE`: usar una base nueva.
No ejecutar comandos de limpieza sobre una instancia con datos reales. Al crear un
contenedor local nuevo, publicar el puerto solo en loopback (p. ej. `127.0.0.1:5435:5432`),
no en todas las interfaces. CI crea una base separada y el test pasó en GitHub para el commit
`f45f2ba`; el despliegue no se ejecutó en ese PR.

### Evidencia

Según el informe del agente de terminal compartido por Daniel, la prueba pasó en
PostgreSQL 14 + PostGIS 3.4.3 real, dentro de `orderfox_m1_test` en un contenedor
local desechable. Salida reportada: `M1: guard, upgrade, PostGIS/GiST, legado,
downgrade y re-upgrade OK`. No tenemos el log completo adjunto ni verificamos esa
ejecución de manera independiente. No se tocó Oracle ni la base local habitual.
Esta prueba no sustituye la validación en una BD espejo restaurada ni el paso 0 de
Oracle; la evidencia posterior de la prueba espejo está más abajo. **VLZ-48 sigue en progreso**, no se debe marcar Done todavía.

Evidencia local del 2026-10-29: suite SaaS **816 pruebas aprobadas** con las variables
ficticias de Clerk de CI; sintaxis Python y generación SQL offline de M1 correctas.
En el sandbox de desarrollo no había PostgreSQL/PostGIS para repetir la prueba; la
evidencia externa consta arriba. En aquella revisión `pip-audit --strict` informó
dos vulnerabilidades en la dependencia entonces existente `filelock==3.20.3`
(CVE-2026-112909 y CVE-2026-112910): la puerta de seguridad CI puede fallar y hay que
resolverlo por separado, sin declarar esta tarea terminada. El commit `69693ef`
retiró `safety` y actualizó `filelock`; CI aprobó la auditoría posteriormente.

La unión de cabezas no cambia tablas por sí misma; si un entorno aún tiene migraciones
anteriores pendientes, Alembic también las aplicará antes de M1. Hay que revisar el
estado y el plan de migración de la BD espejo y de Oracle, no asumir que solo corre M1.

### Revisión inicial de `filelock`

El 2026-10-29 `pip-audit --strict -r requirements-dev.txt` volvió a reportar
CVE-2026-112909 y CVE-2026-112910 para `filelock==3.20.3`; señala como corrección
`4.2.1`. `safety==3.6.2`, usado en dependencias de desarrollo, exige `filelock<4.0`;
la metadata de `safety==3.8.1` conserva ese límite. **No basta subir `filelock` a 4.x**
sin resolver la compatibilidad. Posteriormente se retiró `safety` del entorno de
desarrollo y se actualizó el pin a `4.2.4` (commit `69693ef`).
`pip-audit --strict -r requirements.txt` no reportó vulnerabilidades en esa revisión;
esto no equivale a asegurar la ausencia de riesgos en producción. CI audita
`requirements-dev.txt`; ese gate pasó en la corrida de `f45f2ba`.

## Ensayo en base espejo (2026-10-29)

Respaldo real: orderfox_2026-10-29_03-00.sql.gz (cron diario del servidor),
restaurado en el contenedor aislado orderfox-mirror (PostgreSQL 14 + PostGIS,
según el informe, el cliente PostgreSQL del servidor era 14.24; eso por sí solo
no confirma la versión del servidor). Según el informe, nada se ejecutó contra producción:
solo se leyó el archivo de respaldo por SSH.

- Revisión reportada en el respaldo: `e1f2a3b4c5d6`. **Corrección de la
  interpretación anterior:** `f6a7b8c9d0e1` es antecesor de esa revisión y no
  aparece pendiente en el plan de Alembic desde `e1f2a3b4c5d6`. La marca por
  sí sola no demuestra que el esquema físico esté íntegro ni el estado actual
  de Oracle; verificar ambos antes de desplegar.
- Snapshot previo: 8.722 filas en 35 tablas (incluye vistas de PostGIS).
- `flask db upgrade` -> `downgrade 9f0e1d2c3b4a` -> `upgrade`: OK.
- Tablas nuevas de M1: `delivery_zones`, `marketplace_categories`,
  `push_devices`, `restaurant_marketplace_categories`.
- Ninguna tabla del legado desapareció ni cambió su conteo de filas. El único
  cambio es `geometry_columns` 0 -> 1 (metadato de PostGIS por la geometría
  de `delivery_zones`), esperado.
- El SaaS arranca contra la espejo y lee sus datos: 4 restaurantes, 20 pedidos,
  7 usuarios; `alembic_version` queda en `2f01a1b2c3d4`.

El respaldo y la base espejo contenían datos reales y se mantuvieron fuera de git
(`backups/mirror/` ignorado). Ver el cierre del ensayo a continuación. Esto
**no sustituye** la ventana controlada en Oracle ni autoriza desplegar.

### Cierre del ensayo espejo (2026-10-29)

Copias de prueba eliminadas del equipo: dump local borrado y contenedor
`orderfox-mirror` eliminado junto con **su** volumen anónimo
(`docker volume rm` del volumen exacto del contenedor, sin tocar otros
volúmenes ni servicios). El respaldo original sigue intacto en Oracle
(`orderfox_2026-10-29_03-00.sql.gz`, 23.939 bytes, sin cambios).

La evidencia del ensayo se conserva en este documento y en VLZ-48. El ensayo
**no autoriza el despliegue**: falta la ventana en Oracle con respaldo
verificado de ese momento y la revisión de la revisión y esquema actuales antes
de M1. El reporte anterior de `f6a7b8c9d0e1` pendiente fue corregido arriba.

## Pausa de seguridad del ensayo automatizado

La revisión posterior detectó que el script de ensayo podía aceptar una URL de
otra máquina y ejecutar migraciones en ella; además informaba cambios de conteos
sin fallar y su restauración por tubería no detectaba todos los errores. El
workflow manual también necesitaba verificar la identidad SSH y tratar con más
cuidado las copias de datos reales. **No se usará esa automatización en su forma
anterior.**

Como medida preventiva, `scripts/marketplace/run_m1_mirror.py` está deshabilitado:
termina con error antes de ejecutar comandos o conectarse a una base. El workflow
manual también está deshabilitado y no usa secretos, red, respaldos ni Docker.
El resultado del ensayo en espejo reportado arriba se conserva como evidencia,
pero no prueba por sí solo que el script fuera seguro ni que los datos no hayan
cambiado fuera de los conteos comprobados.

Para reactivar cualquier ensayo automatizado se requiere un diseño y pruebas
independientes de aislamiento de extremo a extremo, conexión solo al contenedor
previsto, detección de fallos de restauración y de diferencias inesperadas,
privacidad y limpieza incluso ante errores; el acceso remoto necesitará verificar
la identidad del servidor. No ejecutar contra Oracle ni con datos reales durante
esas pruebas. La preparación de Oracle, un respaldo recuperable actual y la
aprobación explícita del fundador siguen pendientes antes de desplegar.
