# Primera mirada · app de clientes

**Estado: propuesta inicial para revisión, sin aprobación del fundador.** Es una maqueta independiente, no la app de producción. Ninguna pantalla queda aprobada por existir aquí.

## Cómo verla

Desde la raíz del repositorio:

```sh
python3 -m http.server 4173 --bind 0.0.0.0 --directory docs/05-MARKETPLACE/prototipo
```

Abrir el servidor en el navegador. En computador se ve una presentación con un teléfono central; en celular se muestra la maqueta adaptada. El inicio presenta cuatro categorías: **Comida, Mercado, Farmacia y Tiendas**. Al elegir una se pueden filtrar tipos de producto, abrir un producto o explorar un comercio. La búsqueda encuentra productos y comercios de todas las categorías. Se puede recorrer carrito, dirección, resumen y confirmación simulada; el carrito admite una tienda por pedido. El almuerzo de la casa y la hamburguesa muestran una opción obligatoria y un extra. Pedidos y cuenta son estados de ejemplo.

## Alcance y límites

- Todo es ficticio: categorías ilustrativas, comercios, fotografías generadas, productos, nombres, calificaciones, ubicaciones, tiempos, precios y domicilios. No demuestran disponibilidad o cobertura real. Farmacia contiene únicamente ejemplos de cuidado personal; no modela la venta de medicamentos ni sus requisitos.
- No hay acceso a ubicación, cuentas, base de datos, pagos ni pedidos reales; los cambios desaparecen al recargar. La dirección escrita es una demostración y no verifica cobertura ni cambia la tarifa ficticia. El checkout es solo una demostración de estructura, no un flujo funcional de pago.
- Aún faltan estados y pantallas del recorrido de clientes, las superficies de comercios, repartidores y operador, y sus revisiones respectivas. El mapa completo está en [MAPA-PANTALLAS.md](../MAPA-PANTALLAS.md).
- La aprobación se solicita pantalla por pantalla; esta propuesta no completa D.1 ni D.2 y no autoriza implementar las pantallas del producto.

## Caché del navegador

Los CSS y scripts de `index.html` llevan el mismo parámetro `v`. Al cambiar cualquiera de esos archivos, actualiza el valor en **todos** los recursos; así se evita mezclar el catálogo nuevo con un `app.js` antiguo almacenado por el navegador o el proxy. La prueba `tests/test_marketplace_prototype_cache.py` comprueba que usen la misma versión y que exista un mensaje si JavaScript no carga.

## Comprobaciones de esta propuesta

El 29 de octubre de 2026 se verificaron localmente sintaxis y recorridos automatizados en Chromium (1440 × 950, 390 × 844 y 320 × 568): entrada a las cuatro categorías, filtros, selección y compra simulada de productos distintos de comida, búsqueda global sin sensibilidad a tildes, carrito y rechazo de cambio de tienda. También se probaron opciones de hamburguesa, sustitución aceptada de tienda, regreso al filtro, dirección y búsqueda con texto escapado. No se detectó desbordamiento horizontal en el inicio ni errores JavaScript durante esos recorridos. Esto no sustituye pruebas en dispositivos reales, accesibilidad completa, mala conexión ni revisión visual del fundador.
