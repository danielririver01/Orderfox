# Propuesta M09 — Mercado Pago en Velzia Hub

**9 de diciembre de 2026 · Aprobada por Daniel:** «Apruebo esas vistas».
La aprobación cubre M09 y sus estados mostrados en `capturas/propuesta-m09.png`
y la confirmación de desconexión. Autoriza implementarlas en Hub conservando
la identidad y composición presentadas. No acredita conexión real a MP ni
cierra VLZ-58. La implementación nativa sigue pendiente de validación.

## Alcance y comparación

Superficie: Hub, M09 del mapa de pantallas, VLZ-58 [2.2]. Permite al propietario
conectar/consultar/desconectar su cuenta MP. No activa su verificación comercial
ni muestra fondos, pagos de terceros, una cuenta bancaria ficticia o tarifas
no verificadas. Se contempla exclusivamente el entorno de prueba actual.

Hoy `application-status.tsx` informa que hacen falta cobros conectados a MP;
no hay una vista M09 ni controles para completar ese flujo. La propuesta añade
esa superficie conservando el alta vigente, tipografía, colores, espaciado y
componentes de acción de Hub. Se incorporan un estado destacado y las acciones
correspondientes, no un dashboard ni un rediseño del alta.

Fuentes: `MAPA-PANTALLAS.md` (M05/M09), `ARQUITECTURA-MOVIL.md`, `DISENO-UX.md`,
`ESTUDIO-VISUAL-PREMIUM.md`, `ANALISIS-VISUAL-REFERENCIAS.md`, propuesta
`propuesta-grafito-lima/` aprobada y `operations-theme.ts`. El antecedente M03
se consultó solo para identidad visual; sus requisitos documentales históricos
no sustituyen las decisiones de alta mínima del 4 de diciembre.

## Estados e interacción local

Abrir `index.html`; estilos y lógica están separados. No necesita servidor.
Todos los estados son de muestra, sin conexión a APIs ni autenticación:

- Sin conectar: acción principal que abre la autorización en el futuro flujo real.
- Consultando: acciones deshabilitadas; no muestra estado anterior como confirmado.
- Pendiente: volver a consultar; abrir el navegador no demuestra conexión.
- Conectada: consultar estado y pedir confirmación antes de desconectar.
- Requiere reconexión: autorización nueva; se conserva el historial.
- Error o sin conexión: sin confirmar la cuenta; consulta antes de repetir una acción.
- Confirmación: bloquear cobros nuevos y **solicitar** el cierre de los enlaces,
  sin afirmar que la revocación remota ya terminó; pagos anteriores conservados.

Los botones simulan únicamente estas transiciones. Los textos de maqueta
identifican expresamente los datos de muestra y la ausencia de operaciones MP.
La selección de estados es un control de revisión, no parte de la pantalla móvil.

## Verificación

**110 comprobaciones de navegador aprobadas** en 320, 390, 768 y 1100 px:
sin desbordamiento, controles táctiles de al menos 44 px, estados, acciones
deshabilitadas y confirmación/cancelación de desconexión. Cero errores JS y
cero solicitudes HTTP externas; fuentes locales cargadas. Sintaxis JS/CJS correcta.

Capturas reales del prototipo web en `capturas/`: comparación, seis estados,
confirmación y vista estrecha. Se inspeccionaron visualmente la comparación
y la confirmación. **No son capturas de Expo ni de un dispositivo físico**.
La implementación nativa, su fidelidad, áreas seguras y lector de pantalla se
validarán después de la aprobación. No se cierra VLZ-58 por esta propuesta.

## Implementación nativa y validación visual (9 de diciembre)

El componente real `mobile/apps/comercios/components/hub-mp.tsx` se montó dentro
de `OperationsShell product="hub"` (fuentes, fondo y cabecera reales) con API y
navegador simulados, en una app aislada generada por
`scripts/testing/prepare_hub_mp_qa.cjs`. Corrida con el export web
(`node tests/browser/hub_mp_m09.cjs`):
**23 comprobaciones, 0 fallos, 9 capturas, 0 solicitudes a proveedores**.
Las capturas y la app sintética se generaron solo para la revisión y se
eliminaron tras la aprobación; se regeneran con esos dos comandos.

Cotejo contra las capturas aprobadas: coinciden estructura, copy, jerarquía,
tipografía Plus Jakarta, tarjeta de estado, botón lima y paleta de iconos
(`#526b2b`). Diferencias detectadas y resueltas:

- El modal de desconexión usaba el icono `link` (cadena entera); la referencia
  usa `link_off`. Se añadió el equivalente nativo `unlink` (cadena rota con
  barra diagonal) y se aplicó solo en ese modal.
- La nota «Simulación de diseño · sin cambios en Mercado Pago» del prototipo es
  un aviso de maqueta y no debe aparecer en el producto: se conserva ausente.

Pendiente y no cubierto por esta QA web: verificación en dispositivo/emulador
Android (áreas seguras reales y lector de pantalla) y la conexión real a MP, que
sigue sin sandbox configurado. No se cierra VLZ-58.
