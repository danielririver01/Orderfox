# Especificación: [1.5] Cotización de entrega por ruta (VLZ-55)

**Fuente:** Linear VLZ-55 · **Depende de:** [1.1], [1.4] (ambos hechos)

## Resumen
`POST /api/v1/marketplace/delivery/quote` — cotiza domicilio desde la ubicación del comercio a una dirección del cliente. Clasifica zona **promesa** vs **extendida** (nunca rechaza geográficamente). Cotizar NO crea pedido.

## Reglas de tarifa (TARIFAS-V1 / VLZ-104)
- Zona de promesa: $5.000 hasta 2 km, +$700 por km adicional iniciado
- Cobertura extendida: $6.500 hasta 2 km, +$900 por km adicional iniciado
- Umbral $40.000 en productos = domicilio gratis (el cálculo de gratuidad vive en checkout; aquí devolvemos la tarifa base)

## Criterios de aceptación
1. Cotizar no crea pedido
2. Fuera de zona de promesa devuelve `zone: "extended"` con precio/tiempo (sin muro)
3. Adaptador de rutas propio (interfaz); fallback haversine cuando no hay proveedor configurado
4. ETA con colchón prudente
