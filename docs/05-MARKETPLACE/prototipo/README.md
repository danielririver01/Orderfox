# Primera mirada · app de clientes

**Estado: propuesta inicial para revisión, sin aprobación del fundador.** Es una maqueta independiente, no la app de producción. Ninguna pantalla queda aprobada por existir aquí.

## Cómo verla

Desde la raíz del repositorio:

```sh
python3 -m http.server 4173 --bind 0.0.0.0 --directory docs/05-MARKETPLACE/prototipo
```

Abrir el servidor en el navegador. En computador se ve una presentación con un teléfono central; en celular se muestra la maqueta adaptada. Se puede recorrer inicio, categorías, búsqueda, comercio, producto, carrito, dirección, resumen y confirmación simulada. El almuerzo de la casa y la hamburguesa muestran una opción obligatoria y un extra; el carrito permanece accesible desde el inicio. Pedidos y cuenta son estados de ejemplo.

## Alcance y límites

- Todo es ficticio: comercios, fotografías generadas, nombres, calificaciones, ubicaciones, tiempos, precios y domicilios. No son tarifas calculadas ni validación de cobertura.
- No hay acceso a ubicación, cuentas, base de datos, pagos ni pedidos reales; los cambios desaparecen al recargar. La dirección escrita es una demostración y no verifica cobertura ni cambia la tarifa ficticia. El checkout es solo una demostración de estructura, no un flujo funcional de pago.
- Aún faltan estados y pantallas del recorrido de clientes, las superficies de comercios, repartidores y operador, y sus revisiones respectivas. El mapa completo está en [MAPA-PANTALLAS.md](../MAPA-PANTALLAS.md).
- La aprobación se solicita pantalla por pantalla; esta propuesta no completa D.1 ni D.2 y no autoriza implementar las pantallas del producto.

## Comprobaciones de esta propuesta

El 29 de octubre de 2026 se verificaron localmente la sintaxis JavaScript y el recorrido automatizado en Chromium (1440 × 950, 390 × 844 y 320 × 568): selección obligatoria, extra, totales, carrito global, edición de dirección, confirmación y vaciado. También se comprobaron variantes separadas del mismo producto, rechazo de cambio de tienda y escape de texto de dirección. No se detectó desbordamiento horizontal en el inicio ni errores JavaScript durante estos recorridos. Esto no sustituye pruebas en dispositivos reales, accesibilidad completa, mala conexión ni revisión visual del fundador.
