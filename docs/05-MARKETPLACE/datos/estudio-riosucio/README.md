# Riosucio: estudio geográfico previo a la zona inicial

Actualizado el 4 de diciembre de 2026. **Es investigación, sin cobertura aprobada
ni publicación. Se ejecutaron exactamente 50 consultas tras la autorización
explícita del propietario.** `promise_zone` permanece nulo en el manifiesto del
piloto. VLZ-77 sigue In Progress.

## Datos que sí tenemos

Se hizo una consulta de localización en Nominatim y dos consultas pequeñas en la
instancia regional de Overpass indicada por el [directorio de OpenStreetMap](https://wiki.openstreetmap.org/wiki/Overpass_API).
Los servidores globales consultados antes devolvieron timeout/error; se comprobó
su finalización antes de acudir al regional. No se usan servidores de mapas para
el funcionamiento del producto ni se descargaron tiles.

- Ventana de investigación: oeste -75.720, sur 5.405, este -75.685, norte 5.438.
  **No es un polígono de servicio ni una clasificación promesa/extendida.**
- 332 elementos de calles/anclas: 321 tramos con `highway` y 11 elementos de interés.
- 5.558 geometrías de edificaciones, sin afirmar que el mapa esté completo.
- Ambas respuestas indican base OSM `2026-12-03T23:00:51Z`.
- Origen de sondeo: nodo vial próximo al centro geométrico aproximado de la
  [Plaza de la Candelaria, way 508263502](https://www.openstreetmap.org/way/508263502).
  No se considera una puerta de acceso comprobada ni una decisión final de centro operativo.

`source.geojson` conserva las geometrías, etiquetas originales e identificadores
OSM. `provenance.json` conserva procedencia y hashes de las respuestas descargadas.
Las respuestas originales permanecen en `.pytest_cache/`; los hashes permiten
contrastar esas capturas, no exigir que futuras consultas devuelvan la misma fecha.

Datos © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
distribuidos bajo [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
La atribución también figura en GeoJSON, plan y mapas. Este conjunto derivado se
conserva bajo ODbL; no incorpora datos de rutas Google.

## Mapa y sondeo preparados

[Mapa PNG](mapa-estudio.png), [mapa vectorial SVG](mapa-estudio.svg) y
[plan de puntos](plan-moto.json).

El muestreo selecciona 50 nodos reales distintos de las calles del extracto,
con separación sucesiva para revisar centro y bordes de la ventana. Excluye
escaleras, senderos, vías peatonales y etiquetas explícitas de acceso privado/no
para vehículos/moto. Eso **no certifica** el estado físico, sentido, permiso real
de circulación o acceso de cada punto. Ninguno se usa todavía en cotizaciones.

No se dibuja un círculo ni se presenta una envolvente de edificios como isocrona.
Las marcas azules son destinos pendientes de contrastar; el naranja es el origen
del sondeo. Cincuenta consultas iniciales pueden revelar que hace falta revisar
otros puntos; ampliar la consulta requeriría concretar el alcance y autorización.

La fuente incluye dos parques centrales, terminal y hospital, pero el filtro de
anclas no identificó colegios ni `amenity=marketplace` en esta ventana. Eso refleja
una carencia del extracto consultado, no la inexistencia de esos lugares. Algunas
etiquetas tienen problemas de codificación/nombres sin verificar: se conservan
originales y no se convierten automáticamente en referencias operativas.

## Decisión pendiente: contraste de tiempos en moto

Google documenta [cobertura de moto en Colombia](https://developers.google.com/maps/documentation/routes/coverage-two-wheeled)
y modo [`TWO_WHEELER`](https://developers.google.com/maps/documentation/routes/route_two_wheel).
La [facturación oficial](https://developers.google.com/maps/documentation/routes/usage-and-billing)
lo clasifica como Enterprise, separado de Essentials sin tráfico.

Alcance propuesto y posteriormente autorizado:

- Hasta 50 solicitudes `Compute Routes` de un origen a un destino cada una, con
  los identificadores/coordenadas preparados en `plan-moto.json`.
- Modo moto solo para el estudio. Sin cambiar el adaptador de cotización a moto,
  sin contratar, sin activar APIs nuevas ni modificar claves/permisos/producción.
- Sin reintentos automáticos que dupliquen solicitudes. Detenerse ante error y
  contrastar qué se ejecutó antes de continuar. No se enviarán datos de usuarios.
- La [lista pública](https://developers.google.com/maps/billing-and-pricing/pricing)
  indica US$15/1.000 eventos Enterprise en el primer tramo y franquicia de 1.000/mes.
  Con 50, estimación sin franquicia **US$0,75 antes de impuestos**. No se comprobó
  saldo de franquicia ni contrato de la cuenta; no se promete coste cero ni se
  presenta el número de solicitudes como límite de la factura global de la cuenta.
- Google considera estas rutas de moto beta. El sondeo no prueba tiempos reales
  de reparto, accesos seguros ni la promesa final. Validación operativa posterior.

Daniel respondió **«Autorizar el estudio acotado»** antes de ejecutar las consultas.
La aprobación de este estudio no autoriza el uso general de Enterprise ni el
despliegue/publicación del mapa.

## Resultado del estudio autorizado

[Resumen de ejecución](resultado-estudio.json): **50 intentos, 50 respuestas válidas,
48 puntos con duración estimada ≤720 segundos**, mínimo 137 s y máximo 827 s.
Es el tiempo de ruta estimado desde un origen, no el tiempo total de entrega ni
una medición física con repartidores. No se rellenaron rutas fallidas ni se hicieron
consultas adicionales para mejorar el resultado.

`plan-moto.json` se conserva intacto como entrada histórica de la propuesta;
sus campos `proposal_not_executed`/`provider_calls_made: 0` describen ese artefacto
previo a la ejecución. El resumen y journal son la evidencia de lo ejecutado.
El mapa OSM tampoco se coloreó con tiempos Google ni muestra geometrías de Google.

El colector `scripts/marketplace/run_moto_study.py` verifica el SHA-256 exacto del
plan autorizado, escribe cada intento con fsync **antes** del POST y se detiene
ante error de red/HTTP/formato sin reintentos. Un lock exclusivo impide concurrencia;
un journal existente impide repetir el lote. No se borra/reinicia ese journal para
seguir consultando: las 50 solicitudes autorizadas ya se consumieron.

Evidencia detallada temporal, sin claves ni cuerpos de errores del proveedor:
`.pytest_cache/riosucio-moto-authorized-20261204.jsonl`; su hash y fechas UTC constan
en el resumen. Se solicitaron solamente distancia y duración, sin polilíneas.
La clave se leyó server-side; no se cambió `.env`, Google Cloud ni producción.
La estimación de lista es US$0,75 antes de impuestos sin franquicia; **importe
facturado real no comprobado**. No se contrató un plan ni se amplió el presupuesto.

Ocho pruebas del colector pasaron antes de la ejecución real: autorización/clave,
registro antes de envío, límite 50, bloqueo de repetición, HTTP 302/403/429/500,
timeout incierto sin filtración de secretos y rechazo de plan modificado. El fallo
inicial esperado se conserva en `.pytest_cache/moto-study-red.log`.

## Contradicción corregida en la cotización existente

`COTIZACIONES.md` aprueba Essentials y pospone comprar tráfico. El adaptador
pedía `TRAFFIC_AWARE`, que según Google factura Pro. Se reprodujo primero con una
prueba y se cambió localmente a `TRAFFIC_UNAWARE`; conserva DRIVE, contrato API,
reglas de tarifa e inmutabilidad de pedidos ya confirmados. Nuevas cotizaciones
pueden tener otra distancia/ETA según la respuesta sin tráfico del proveedor.
No se afirma que sean tiempos de moto. Sin llamadas reales en esta validación.

Pruebas de rutas: **13 aprobadas**. Suite general: **1.559 aprobadas**, 192,49 s;
evidencia `.pytest_cache/routes-essentials-full.log`. El fallo previo está en
`.pytest_cache/routes-essentials-red.log`. GO no se editó y no hubo despliegue.

Pruebas de generación: **7 aprobadas**, con nodos/plan rastreables a los datos
versionados, límite de 50, origen real, sin ejecución/falsa cobertura y atribución.
Ruff/`py_compile` correctos. Mapa PNG inspeccionado visualmente.

## Reproducir sin llamadas externas

```powershell
./.venv/Scripts/python.exe -m scripts.marketplace.build_riosucio_study .pytest_cache/riosucio-osm-roads-regional.json .pytest_cache/riosucio-osm-buildings.json docs/05-MARKETPLACE/datos/estudio-riosucio
```

El generador transforma capturas locales, no abre conexiones. Las geometrías
versionadas también permiten contrastar el plan sin red mediante sus tests.
Faltan completar/contrastar las anclas y la huella continua, estudiar tiempos,
definir el polígono inicial y validarlo en PostGIS antes de preparar su publicación.
