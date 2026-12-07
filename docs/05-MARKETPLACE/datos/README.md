# Datos operativos del piloto · VLZ-77

Actualizado el 4 de diciembre de 2026. **Cargador y consumo de versiones preparados
y probados en PostgreSQL aislado. Sin datos operativos cargados en la BD local o
producción, ni conexión a cotizaciones públicas, pedidos o pagos. VLZ-77 sigue In Progress.**

## Qué contiene el manifiesto

`riosucio-piloto-v1.json` reúne las cifras vigentes de `TARIFAS-V1.md`:
promesa $5.000/2 km + $700 por km adicional iniciado; extendida $6.500/2 km + $900;
gratuidad desde $40.000 en productos financiada por Velzia; mínimo $10.000;
comisión general 12%, supermercado 10%, bolsa 10% de la comisión.

Son datos de preparación basados en las decisiones documentadas. El archivo no
firma una aprobación nueva: editar sus importes no autoriza cambiar tarifas reales.
Se mantiene pendiente el tratamiento de descuentos y no se generan pagos.

`promise_zone: null` es deliberado: no se inventó el mapa de Riosucio, no se copió
un fixture de PostGIS y no se usó un círculo de distancia como zona de promesa.
Se añadió un [estudio con calles y edificaciones OSM y plan de sondeo](estudio-riosucio/README.md),
identificado como investigación y separado del polígono operativo. Daniel autorizó
un lote acotado: 50 rutas de moto consultadas, 48 con estimación ≤12 min desde el
origen. No acreditan por sí solas una isocrona ni una zona aprobada.

## Comprobar antes de cargar

Desde la raíz del repositorio:

```powershell
./.venv/Scripts/python.exe -m scripts.marketplace.pilot_manifest docs/05-MARKETPLACE/datos/riosucio-piloto-v1.json
```

El comando funciona sin importar Flask/settings ni leer `.env`; no abre conexiones,
no escribe en la BD y no llama a proveedores. Comprueba campos, COP enteros,
porcentajes, claves JSON repetidas y estructura geográfica; genera SHA-256 canónico.
El código de salida **2** indica que faltan puertas de carga. **1** indica entrada
inválida. Un preflight no certifica topología, tiempos de ruta ni autenticidad de
las referencias de evidencia; esas comprobaciones requieren el paso espacial real.

`preview_tariff()` permite contrastar escenarios desde los datos sin tocar la API:
recibe cobertura explícita, metros enteros de ruta y productos sin descuentos.
No deriva cobertura de kilómetros. Devuelve `simulation_only`, importe al cliente,
total, oferta íntegra al repartidor, financiación de Velzia y hash del manifiesto.
Por ejemplo, 3.200 m extendida y productos $30.000 → cliente $8.300 de domicilio,
total $38.300; con productos $40.000 → cliente $0 y Velzia financia $8.300. No es
una simulación completa de rentabilidad: no calcula impuestos, costes MP ni ledger.

## Qué falta para cumplir VLZ-77

1. Obtener la huella urbana y las anclas del método de `ZONA-RIOSUCIO.md`; conservar
   fuente, fecha, sistema de coordenadas y evidencia de uso. Preparar la v0 desde
   datos, sin pedir al propietario que memorice los barrios.
2. Contrastar la zona con tiempos por calles de aproximadamente 12 minutos desde
   el centro y guardar los puntos/rutas de referencia. Una cartografía base no es
   una isocrona; una ruta en automóvil no acredita por sí sola tiempos en moto.
3. Transformar a WGS84/EPSG:4326, comprobar en PostGIS validez, tipo, anclas y
   cobertura dentro/fuera/borde. El validador Python no sustituye estas pruebas.
4. **Implementada y probada la preparación transaccional** descrita abajo. Falta
   ejecutar la carga de los datos reales, con categoría de supermercado identificada
   por su ID real y actor operador activo; no sustituirlos por fixtures.
5. Conectar la lectura de reglas a las cotizaciones públicas manteniendo contratos y snapshots
   de pedidos existentes. Probar que una versión nueva afecta cotizaciones futuras
   sin alterar pedidos confirmados. No desplegar a producción por esta tarea.
6. Recoger 3–5 revisiones durante VLZ-75 para refinar v0→v0.1/v1. **No exigirlas
   antes de la primera v0:** VLZ-75 depende de VLZ-77, y eso produciría un ciclo.

La financiación/liquidación real permanece en VLZ-104/58/61/59. El caso de descuentos
no se decide aquí. La UI y el comportamiento actual de GO permanecen sin cambios.

## Fuente cartográfica localizada, todavía sin procesar

El [catálogo oficial ICDE/IGAC de Riosucio 1:10.000](https://metadatos.icde.gov.co/geonetwork/srv/api/records/Carto10000_Metadato_17614_20250130)
describe cartografía de 2025 publicada en 2026, referencia EPSG:9377 y formatos
vectoriales. Es una posible fuente base para el estudio, no una zona aprobada ni
un resultado de tiempos de entrega. El catálogo declara licencia CC BY-SA 4.0;
conservar atribución y revisar sus condiciones antes de distribuir derivados.
No se descargaron ni transformaron sus capas en esta entrega. El lector web no pudo
abrir el enlace XML; se recuperó posteriormente el XML público por HTTP y se revisó.
Es metadata (33.720 bytes), sin recursos de descarga de capas en sus enlaces online.
No se atribuyen coordenadas ni tiempos de ruta a datos que no se hayan inspeccionado.

## Persistencia y lectura implementadas

La migración aditiva `cd92f3a4b5c6`, después de `bc81e2f3a4b5`, añade:

- `marketplace_operating_versions`: ciudad/versión únicas, manifest y hash de origen,
  umbral, mínimo, bolsa, categoría vinculada, operador y fecha UTC.
- `delivery_tariff_rules`: importes y metros incluidos para promesa y extendida.
- `commission_rules`: alcance, porcentaje, versión y campos de vigencia del diseño
  de datos. La parte de comisiones de M4 se incorpora aquí por ser requerida por
  VLZ-77; M4 deberá ampliar/reutilizar esta tabla, no crear otra fuente de verdad.
  No se incorporan pagos, ledger ni un enlace de comisión al pedido en esta entrega.

`app/services/pilot_configuration_service.py` proporciona:

- `stage_configuration()`: exige PostgreSQL y operador activo; recibe explícitamente
  la categoría de supermercado. Guarda toda la versión en una transacción, serializa
  cargas concurrentes por ciudad y permite repetición idéntica. Cambiar datos o
  categoría con el mismo nombre de versión se rechaza; requiere una versión nueva.
- Si hay geometría, PostGIS comprueba validez, área y ausencia de vacío; la zona
  guardada queda **inactiva**. Sin mapa se puede guardar el borrador de precios,
  sin generar una geometría ficticia. No se asigna la zona a comercios existentes.
- `read_configuration()`: consume las tablas y contrasta importes, comisiones y
  política con su evidencia de origen antes de devolverlas.
- `preview_configuration()`: ensaya importes usando una versión concreta persistida,
  sin publicar ni cobrar. Una v2 de ensayo no sobrescribe la v1 ni cambia pedidos.

Las filas están protegidas contra UPDATE/DELETE mediante triggers de PostgreSQL;
corregir significa crear otra versión. El downgrade rechaza borrar un historial
con datos. No se convierten configuraciones en tarifas vigentes al cargarlas:
las comisiones preparadas tienen `valid_from` nulo y toda lectura devuelve estado
`staged` y tráfico público deshabilitado. El mapa/isocrona necesita validación real
antes de diseñar y aplicar la publicación de una versión.

El servicio posee su transacción y rechaza sesiones con escrituras ajenas pendientes.
Ante un fallo después de escribir SQL, revierte precios, comisiones y configuración
en conjunto. No envía mensajes, consulta proveedores ni activa cuentas.

## Evidencia técnica

- Pruebas escritas primero: importación falló porque el módulo aún no existía
  (`.pytest_cache/pilot-manifest-red.log`).
- 42 pruebas específicas: cifras aprobadas, umbral inclusivo, redondeo por kilómetro
  iniciado, cobertura independiente de distancia, financiación sin descuento al
  repartidor, entrada inválida, claves duplicadas y mapa no certificado.
- Persistencia test-first en PostGIS efímero: el primer caso falló por ausencia del
  servicio (`.pytest_cache/pilot-persistence-red/postgresql.log`). Después pasó la
  suite completa PostgreSQL: **20 aprobadas**, 13,11 s, incluidas ocho nuevas de
  configuración y las regresiones de pedidos, cotización y alta. Se comprobó la
  eliminación del contenedor propio y conservación de los anteriores.
- Las pruebas nuevas comprueban datos persistidos mediante conexiones independientes,
  replay, versiones, categoría/operador inválidos, rollback posterior al flush SQL,
  geometría autointersectada rechazada, zona inactiva, triggers, dos operadores
  concurrentes y aislamiento de escrituras ajenas.
- Suite general: **1.559 aprobadas**, 204,03 s; evidencia local en
  `.pytest_cache/pilot-persistence-full.log`. Ruff y `py_compile` correctos.
- Se registraron modelos nuevos y la migración aditiva; los tests de cadena migratoria
  exigen el nuevo head único. Sin cambios en UI, entorno, dependencias ni los servicios
  actuales de carrito/checkout/cotización. No se ejecutó la migración fuera de las
  bases de ensayo efímeras, ni se hicieron nuevos commits/push.
- Suite rápida de regresión: **771 aprobadas, 772 deseleccionadas**, 97,28 s;
  incluyó los 26 casos iniciales del manifiesto. Los 42 casos finales se ejecutaron
  aparte después de añadir las simulaciones. Resultados en
  `.pytest_cache/pilot-manifest-quick.log` (artefacto local ignorado).

## Actualización de reanudación · 7 de diciembre de 2026

La publicación y el consumo por versión ya están implementados en los servicios
de cotización, carrito y checkout, con auditoría inmutable, vigencia y aviso de
15 días para reemplazos, umbrales desde datos y snapshots de pedidos intactos.
Última suite general registrada: 1.575 aprobadas; evidencia en
`.pytest_cache/pilot-publication-full.log`. No se aplicaron las migraciones
cd92f3a4b5c6/de03a4b5c6d7 fuera de bases de ensayo desechables.

Ahora existe una [propuesta de huella real v0](estudio-riosucio/PROPUESTA-HUELLA-V0.md),
validada en PostGIS junto con las regresiones transaccionales: **32 aprobadas**.
Daniel aprobó después el contorno como base v0. Se creó el manifiesto nuevo
`riosucio-piloto-v1-zona-v0.json` y se preparó en PostgreSQL local: zona inactiva,
dos tarifas/dos comisiones, cero publicaciones y replay sin duplicados. El archivo
inicial `v1` permanece sin sobrescribir. [Carga y límites](CARGA-LOCAL-V0-2026-12-07.md).
35 pruebas PostGIS y 1601 generales aprobadas. Pendientes accesos y puesta operativa;
no es una isocrona. VLZ-77 sigue In Progress, GO/producción intactos.
