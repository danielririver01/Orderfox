# Riosucio: propuesta de huella urbana v0

Preparada el 7 de diciembre de 2026 para VLZ-77. **Aprobada después como base v0,
sin publicación operativa.** Ver [decisión del propietario](APROBACION-CONTORNO-V0.md).
El manifiesto inicial conserva `promise_zone=null`; la versión nueva `v1-zona-v0`
incorpora el contorno y está preparada en PostgreSQL local como zona inactiva.

![Propuesta de huella](propuesta-huella-v0.png)

## Qué representa

Polígono WGS84 válido, aproximadamente **2,25 km²**, 216 vértices, derivado de
5.391 de las 5.558 edificaciones del extracto OSM y nueve áreas de equipamientos
públicos/parques. Incluye las referencias de parque, hospital, terminal, alcaldía,
dos colegios y sector comercial. Estar dentro geométricamente no verifica la
entrada, el permiso de circulación ni un tiempo de ruta.

- [Geometría y parámetros](propuesta-huella-v0.geojson).
- [Referencias de anclas](anclas-estudio.json): colegios ubicados aproximadamente
  por intersección de calles, sin afirmar que sean puertas verificadas.
- Fuente: [extracto OSM](source.geojson), SHA-256
  `93d5424e3e59b523e630072163a99f840c0e1c258d9aa586f2d83b4bb6ed1b40`.
  © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright).

## Método reproducible y sus límites

`scripts/marketplace/derive_riosucio_candidate.py` recibe una conexión aislada y
los datos locales; no lee credenciales, llama proveedores ni publica datos.
Transforma a [UTM 18N, EPSG:32618](https://epsg.io/32618), selecciona el grupo
continuo de edificios/predios más cercano al origen del estudio con separación
máxima de 50 m, une márgenes de 30 m, rellena huecos interiores y simplifica
20 m conservando topología. Estos parámetros son de investigación y requieren
revisión operativa. No constituyen una isocrona ni una delimitación oficial.

El catálogo del PostGIS de ensayo no tenía EPSG:9377; se utilizó UTM 18N, que
incluye Riosucio, sin modificar catálogos ni dependencias. La envolvente cóncava
excedió el límite de ejecución: la derivación final usa unión de márgenes.
La primera unión solo de edificios dejó fuera el hospital; la prueba lo detectó.
Se incorporaron los predios públicos explícitos del mismo OSM, sin mover anclas
ni dibujar ampliaciones manuales. La prueba de hospital se conservó.

El mapa mantiene proporciones locales, norte, escala aproximada, contorno completo
y etiquetas con llamadas para evitar solapamientos. No contiene tiempos ni rutas
Google superpuestos. El estudio anterior de 50 rutas sigue siendo un muestreo
desde un origen; no demuestra tiempos entre todos los comercios y destinos.
**No quedan consultas autorizadas de aquel cupo.**

El [contraste agregado con el sondeo guardado](contraste-huella-sondeo.json) deja
14 de los 50 puntos dentro del contorno; esos 14 tenían estimaciones ≤12 minutos.
Fuera quedan 36: 34 también ≤12 minutos y dos mayores. Por tanto, esta propuesta
es más acotada que el alcance de las muestras favorables y no se ajustó para
abarcar todos los puntos rápidos. Clasificación mediante cruce de rayos sobre OSM,
contrastada independientemente con `ST_Covers` en PostGIS; diario original
comprobado por SHA-256. **Cero consultas nuevas.** El mapa sigue sin datos Google.

## Sector comercial: referencia temporal

El [Decreto municipal 151, del 4 de diciembre de 2026](https://riosucio-caldas.gov.co/wp/wp-content/uploads/2026/12/DECRETO-151-MODIFICA_DECRETO_ARTICULOS_PIROTECNICOS.pdf#page=4),
páginas 4 y 7, documenta comerciantes de la plaza de mercado reubicados
temporalmente en la Plaza de la Candelaria. Se usa el punto representativo OSM
del parque como referencia del sector, **no como ubicación de cada puesto ni
como acceso de recogida**. Confirmar vigencia y puntos de recogida antes de operar;
no asumir que la plaza histórica está habilitada ni que la reubicación es permanente.

## Validación y siguiente decisión

Ensayo con PostgreSQL/PostGIS desechable: **32 pruebas aprobadas**, incluidos
polígono único válido, procedencia, límites de área, anclas dentro, un punto lejano
fuera y ausencia de activación. También pasaron las regresiones de publicación,
concurrencia, cotización, snapshots y rollback. Evidencia:
`.pytest_cache/riosucio-geography-postgresql/postgresql.log`.
El contenedor propio se eliminó y los servicios anteriores se conservaron.

Antes de introducirla como zona de promesa: contrastar accesos y bordes con la
evidencia vial disponible; someter la propuesta concreta a revisión del propietario.
No certificar una promesa universal de doce minutos con este contorno. Las entrevistas
de VLZ-75 refinan la v0 después; no son requisito circular para preparar la propuesta.
VLZ-77 sigue **In Progress**. Carga local inactiva comprobada; sin producción ni cambios de GO.

Daniel aprobó el contorno como base v0 y autorizó el resumen breve en VLZ-77.
Ese resumen se publicó correctamente tras la autorización. Los detalles internos
antes rechazados no se enviaron. Ver [recibo de carga local](../carga-local-v0-2026-12-07.json).

Para reproducir el mapa sin red:

```powershell
./.venv/Scripts/python.exe -m scripts.marketplace.render_riosucio_candidate docs/05-MARKETPLACE/datos/estudio-riosucio docs/05-MARKETPLACE/datos/estudio-riosucio/propuesta-huella-v0.geojson docs/05-MARKETPLACE/datos/estudio-riosucio/propuesta-huella-v0.png
```
