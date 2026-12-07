# Selección de pruebas por superficie e impacto

Política aprobada por Daniel el 7 de diciembre de 2026. Sustituye la obligación
de ejecutar la suite combinada al tocar carpetas genéricas. El objetivo es
verificar el cambio y sus dependencias reales, sin probar productos ajenos.

## Elegir antes de ejecutar

1. Identificar qué comportamiento cambia, qué superficie lo consume y qué
   dependencias se modifican. Mirar imports, contratos y pruebas existentes.
2. Seleccionar los archivos/casos que demuestran sus AC y regresiones. Anunciar
   esa selección y su motivo; no empezar por `pytest` sin rutas.
3. Añadir contratos compartidos concretos cuando exista una dependencia real.
   Registrar un modelo nuevo en `app/models/__init__.py`, añadir un blueprint,
   configuración sandbox o una migración aditiva de Marketplace no exige por sí
   solo recorrer catálogo, reservas, Copilot, suscripciones o menú QR del SaaS.
4. Ampliar solo ante fallos, cambios posteriores o riesgos que la selección no
   cubra. No repetir todas las comprobaciones en cada pequeña edición.

| Cambio | Validación pertinente |
|---|---|
| GO / Hub / Rider | Tipos y pruebas del workspace afectado; estados e interacción de esa app. Paquetes compartidos: sus consumidores reales |
| Control web | Sus pruebas de rutas, permisos, JS/CSS y revisión responsive; no todo el dashboard SaaS |
| Backend Marketplace | Tests del servicio/endpoint y contratos consumidores; dinero, migraciones, locks o triggers con PostgreSQL aislado |
| SaaS Flask/Astro | Pruebas de los módulos SaaS afectados y su frontend; no todas las apps móviles |
| Autenticación/base ORM/runtime compartidos | Contratos concretos de los consumidores que cambian; general solo si el impacto transversal no queda cubierto |
| Solo documentación | Revisión del contenido, rutas/enlaces y `git diff --check`; sin suites de producto |

**Móvil puede depender del backend.** Cambiar una API que usa GO requiere sus
pruebas de API, además de las del cliente; no implica ejecutar toda la web SaaS.
Tampoco se considera que todo lo escrito en Python sea SaaS ni que toda web sea
el mismo producto: Control y Astro tienen responsabilidades distintas.

## Comandos acotados

Python, siempre con rutas/casos elegidos por el cambio:

```powershell
./.venv/Scripts/python.exe -m pytest tests/test_marketplace_mp_recovery.py -q --no-cov -p no:randomly
```

PostgreSQL: seleccionar archivos o node IDs explícitos. El runner conserva el
contenedor desechable, identidad verificada, esquema migrado y limpieza segura;
no puede usar una base existente. Las fixtures de migración necesarias siguen
siendo parte de la preparación, aunque no se ejecute la suite completa.

```powershell
./.venv/Scripts/python.exe -m scripts.testing.run_local_postgresql --tests tests_postgresql/test_mp_recovery.py::test_found_preference_can_resume_without_rewriting_original_or_posting --artifacts .pytest_cache/recovery-targeted
```

Para toda la suite PostGIS existe `--all`, una elección explícita, no un default.
Sin `--tests` ni `--all`, el runner debe rechazar antes de crear el contenedor.

Tipos de una app concreta, desde `mobile/`:

```powershell
npm run typecheck --workspace @velzia/clientes
```

Usar `@velzia/comercios` o `@velzia/repartidores` según corresponda. No ejecutar
todos los workspaces ni compilar el CSS del SaaS para un cambio exclusivo de GO.
Si existen pruebas del componente/paquete editado, ejecutarlas también; compilar
no demuestra interacción correcta ni fidelidad visual.

## Cuándo ampliar

`pytest -m "marketplace or core" --no-cov` es una suite amplia de Marketplace y
contratos: puede servir para un cambio transversal de ese backend. No es la
respuesta automática a cada modificación y su nombre «rápida» no garantiza tiempo.

La suite general local combinada se reserva para una solicitud explícita del
propietario o un impacto transversal demostrado que no cubran contratos
focalizados. Indicar antes la razón. Estar preparando un merge no cambia el
alcance por sí solo. El CI actual mantiene su configuración; esta política no
autoriza modificarlo ni ejecutar su misma suite localmente por inercia.

## Mantener la calidad

No eliminar casos negativos, concurrencia, permisos, rollback ni aserciones
económicas para acelerar. No sustituir PostgreSQL por SQLite cuando se comprueben
efectos que dependan de PostgreSQL. Confirmar el código de salida y los resultados
reales, y comprobar que las aserciones cubran los requisitos.

Una suite interrumpida no es una suite aprobada. Guardar la evidencia válida de
las pruebas específicas que sí terminaron y reportar lo que siga pendiente.
