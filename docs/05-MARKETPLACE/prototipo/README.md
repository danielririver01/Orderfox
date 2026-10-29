# Primera mirada · app de clientes

**Estado: propuesta inicial para revisión, sin aprobación del fundador.** Es una maqueta independiente, no la app de producción. Ninguna pantalla queda aprobada por existir aquí.

## Cómo verla

Desde la raíz del repositorio:

```sh
python3 -m http.server 4173 --bind 0.0.0.0 --directory docs/05-MARKETPLACE/prototipo
```

Abrir el servidor en el navegador. En computador se ve una presentación con un teléfono central; en celular se muestra la maqueta adaptada. En el teléfono se puede desplazar el contenido y recorrer inicio, categorías, búsqueda, comercio, producto, carrito, resumen y confirmación simulada. Pedidos y cuenta son estados de ejemplo.

## Alcance y límites

- Todo es ficticio: comercios, fotografías generadas, nombres, calificaciones, ubicaciones, tiempos, precios y domicilios. No son tarifas calculadas ni validación de cobertura.
- No hay acceso a ubicación, cuentas, base de datos, pagos ni pedidos reales; los cambios desaparecen al recargar. El checkout es solo una demostración de estructura, no un flujo funcional de pago.
- Aún faltan estados y pantallas del recorrido de clientes, las superficies de comercios, repartidores y operador, y sus revisiones respectivas. El mapa completo está en [MAPA-PANTALLAS.md](../MAPA-PANTALLAS.md).
- La aprobación se solicita pantalla por pantalla; esta propuesta no completa D.1 ni D.2 y no autoriza implementar las pantallas del producto.

## Comprobaciones de esta propuesta

El 29 de octubre de 2026 se verificaron localmente la sintaxis JavaScript, navegación y carrito de una tienda, cantidades y totales, búsqueda, resumen y confirmación ficticia. Se recorrió el flujo principal en Chromium automatizado, con capturas de escritorio (1440 × 950) y móvil (390 × 844); en esa anchura móvil no se observó desbordamiento horizontal y no se registraron errores de JavaScript. También se probaron estados y búsqueda en DOM simulado. Esto no sustituye pruebas en dispositivos reales, accesibilidad completa, mala conexión ni revisión visual del fundador.
