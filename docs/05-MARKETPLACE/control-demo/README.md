# Demostración interactiva de Velzia Control

Abrir `index.html` directamente. No necesita servidor, cuenta ni instalación.
Usa el HTML, estilos y lógica de presentación de Control con datos ficticios en
memoria. Permite buscar, revisar documentos de muestra y simular decisiones.
Recargar restablece la muestra. No publica comercios ni consulta API o documentos reales.

Actualizada con las tarjetas de excepciones aprobadas: el cuerpo muestra detalles,
y Aprobar/Rechazar están dentro de cada tarjeta. Solo se simulan casos excepcionales;
los resultados no vienen de un proveedor real. La aprobación pide resolver las
alertas y ambas decisiones requieren motivo y confirmación.

Ver [implementación, capturas y pruebas](../CONTROL-EXCEPCIONES-2026-12-04.md).

La plantilla interna `app/template/marketplace-control/index.html` requiere Flask
y no debe entregarse como demostración independiente.

Para actualizar esta demo desde el código de producto:
`python -m scripts.testing.build_control_demo`. No editar `demo.js` a mano.
