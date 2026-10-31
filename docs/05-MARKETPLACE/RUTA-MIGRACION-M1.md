# Ruta de migración hacia M1 — revisión VLZ-48

**Revisión estática, no una consulta a producción ni autorización para desplegar.**
El respaldo ensayado por el agente local el 2026-10-29 reportó en `alembic_version`
`e1f2a3b4c5d6`. Puede que el estado real haya cambiado; una revisión marcada tampoco
prueba por sí sola que todas las operaciones históricas se ejecutaron (por ejemplo,
si se usó `stamp` o el esquema se alteró manualmente).

## Corrección importante: `f6a7b8c9d0e1` no es pendiente desde `e1f2a3b4c5d6`

El grafo del repositorio es:

```text
... → f6a7b8c9d0e1 → b8c9d0e1f2a3 → e1f2a3b4c5d6
       └──────────────────────────────────┐     │
                                          └─ 9f0e1d2c3b4a → 2f01a1b2c3d4 (M1)
```

`9f0e1d2c3b4a` declara ambos padres, pero el primero ya es antecesor del segundo.
El reporte anterior que interpretó `f6a7b8c9d0e1` como pendiente desde `e1f2a3b4c5d6`
era incorrecto. Consultando el grafo y generando SQL **offline** desde esa revisión,
Alembic planea solo:

1. `9f0e1d2c3b4a`: revisión de unión vacía, solo actualiza la marca de Alembic.
2. `2f01a1b2c3d4`: guard de extensiones y cuatro tablas nuevas, sus restricciones
   y sus índices. El puente referencia `restaurants`; aunque M1 no altera columnas
   de la tabla viva, la FK requiere permisos y puede adquirir bloqueos.

La prueba `tests/test_m1_migration_path.py` protege la interpretación del grafo. Si
la base real tiene **otra** revisión o varias filas en `alembic_version`, no se debe
extrapolar este camino: generar y revisar su plan específico en una copia aislada.

## Control previo a cualquier ventana de despliegue

1. El fundador autoriza explícitamente la operación. Confirmar destino, versión real
   del **servidor**, servicios, revisión actual y esquema físico; la versión del
   cliente `psql` no demuestra la versión del servidor. No copiar datos personales ni
   credenciales a Linear, al repo o a logs.
2. Crear un respaldo actualizado, protegido y restaurado satisfactoriamente en un
   entorno aislado. El ensayo de una copia anterior es evidencia útil, pero no es el
   respaldo fresco ni demuestra por sí solo igualdad de contenido: los conteos no
   detectan cambios de valores. Comprobar integridad, tiempos, capacidades de
   recuperación y permisos sin activar trabajos o integraciones reales en el espejo.
3. Confirmar disponibilidad y presencia de `postgis` y `pg_trgm` en **la base
   correcta** y capacidad de instalación controlada fuera de Alembic. Antes del merge,
   revisar privilegios, bloqueos, espacio, compatibilidad y la ruta exacta del upgrade.
4. El deploy actual toma código y dependencias antes de migrar y solo después reinicia
   y comprueba salud. Un fallo de migración aborta el script, pero no garantiza por sí
   mismo una vuelta automática del código ni la recuperación del servicio. Definir y
   ensayar rollback integral y responsables antes de autorizar el merge.
5. El downgrade de M1 **borra sus tablas y datos**. Nunca ensayarlo en producción;
   restauración y decisiones de recuperación deben ejecutarse con el plan aprobado.

El ensayo automatizado antiguo está deshabilitado por seguridad. No lo reutilizar ni
reactivarlo hasta rediseñarlo y probarlo como se explica en `ARRANQUE-M1.md`.

Para el procedimiento de contingencia y su simulacro previo, ver [PLAN-REGRESO-M1.md](PLAN-REGRESO-M1.md).
