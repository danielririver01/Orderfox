# Misión 03 — PostgreSQL e integridad transaccional

Fecha: 2026-11-18.

**Estado: BLOQUEADA en la Fase 1. No completada.**

> Estado histórico de la Misión 03. El bloqueo local se resolvió posteriormente
> en [Misión 03B](MISION03B-POSTGRESQL.md), con un contenedor nuevo verificado y
> tres contratos PostgreSQL ejecutados. Se conserva este diagnóstico original.

Se aplica la instrucción del propietario: «Si no existe un entorno aislado
verificable, detener la ejecución y documentar el bloqueo». No se sustituyó
ese entorno por el PostgreSQL local ni por una conexión comercial.

## Plan y estado revisados

- Plan aprobado: [PLAN-PRUEBAS-POSTGRESQL-AISLADO.md](PLAN-PRUEBAS-POSTGRESQL-AISLADO.md).
- Código revisado en `main`, HEAD `a593ded`, más los cambios locales previos.
  No se hicieron commits ni push. Un ensayo remoto del HEAD por sí solo no
  validaría el estado de trabajo actual.
- `.github/workflows/ci.yml` declara un servicio efímero
  `postgis/postgis:14-3.4`; su imagen es reutilizable para un job dedicado.
- El workflow actual configura el usuario inicial del servicio y ejecuta
  migraciones y ensayos M1/M2. No existe todavía el provisionamiento propuesto
  de una base `velzia_test_<nonce>`, rol restringido exclusivo y marcador
  aleatorio verificable para esta suite transaccional.
- `app/runtime.py` mantiene el rechazo de PostgreSQL cuando `TESTING=True`.
  No se relajó esa protección ni se modificó la suite rápida SQLite.

## Comprobaciones de disponibilidad, sin conexiones SQL

| Comprobación | Resultado observado |
|---|---|
| `TEST_POSTGRESQL_URL` | No configurada en el proceso. No se leyó `.env`. |
| Contexto de ejecución | `CI`, `GITHUB_ACTIONS`, `RUNNER_TEMP` y `M1_CI_POSTGRES_CONTAINER_ID` no configurados. |
| Cliente Docker | Instalado; contexto seleccionado `desktop-linux`. |
| Motor Docker | Inaccesible: no existe la tubería `dockerDesktopLinuxEngine`. |
| Inventario de contenedores e imagen PostGIS | No pudo obtenerse porque el motor no responde. No implica que no existan imágenes o contenedores detenidos. |
| GitHub CLI | Instalado; `gh auth status` informa que su token es inválido. Esto no determina el estado de autenticación del conector GitHub de Codex. |

No se arrancó Docker Desktop, ningún servidor PostgreSQL ni un contenedor
existente. No se sondeó el puerto 5432, se consultaron credenciales comerciales
ni se abrieron conexiones a bases de datos. No se activó un workflow remoto.

## Resultados y archivos modificados en esta misión

| Entregable | Resultado |
|---|---|
| Infraestructura utilizada para contratos | Ninguna: no se verificó una instancia habilitada para esta misión. |
| Pruebas PostgreSQL añadidas | 0; Fase 2 no iniciada por la condición de parada. |
| Pruebas PostgreSQL ejecutadas | 0; sin resultados ni tiempos de contratos que reportar. |
| Pruebas SQLite ejecutadas en esta misión | 0; se detuvo antes de Fase 3 y no hubo cambios ejecutables que validar. |
| Última referencia SQLite, histórica | Misión 02: 1135 aprobadas, 1469 advertencias, 197,69 s, cobertura 66,37 %. No es una ejecución nueva. |
| Defectos funcionales descubiertos | No evaluados: no se ejecutaron los contratos críticos. |
| Archivos modificados | Únicamente este informe; el código, pruebas, workflow y plan previos se conservaron. |

## Condiciones concretas para reanudar

1. Disponer de un job dedicado y efímero de CI con la versión exacta a validar,
   reutilizando la imagen PostGIS existente y sin secretos de despliegue.
2. Provisionar una base y un rol únicos por ejecución. El rol de pruebas no
   tendrá superusuario, CREATEDB, CREATEROLE, replicación ni acceso a bases ajenas.
   El provisionador preparará PostGIS/pg_trgm y el marcador aleatorio.
3. Entregar exclusivamente `TEST_POSTGRESQL_URL` y la identidad esperada del
   destino provisionado. Verificar URL, host/puerto, base, rol, marcador y
   privilegios antes de migraciones, escrituras o limpieza. No basta el nombre
   de la base ni que el host sea local.
4. Ampliar la factory con el perfil PostgreSQL verificado previsto por el plan,
   conservando `TESTING=True`, correo capturado, scheduler apagado y las guardas
   SQLite actuales. No habilitar una excepción genérica a cualquier servidor.
5. Implementar solamente los contratos A y B de esta misión: solicitudes
   concurrentes con la misma clave y rollback tras escrituras parciales de
   pedido, líneas, contador y evento, observados desde conexiones independientes.
6. Si aparece un defecto funcional, conservar y presentar primero su evidencia
   antes de corregir producción. Después ejecutar PostgreSQL y la suite SQLite,
   registrando resultados y tiempos reales.

No se implementaron cambios funcionales ni mutation testing. La misión queda
pendiente de un entorno verificable; este informe no certifica idempotencia
concurrente ni atomicidad en PostgreSQL.
