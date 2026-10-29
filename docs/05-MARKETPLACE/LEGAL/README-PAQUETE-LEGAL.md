# Paquete legal de arranque v1.0 — SOLO USO INTERNO

> Este archivo **no lo ve ningún tercero**. Aquí vive la verdad incómoda para que en los documentos
> firmables no tenga que vivir: el paquete es **autogestionado**, sin revisión de abogado, por
> decisión consciente del fundador (presupuesto legal externo = $0 en el arranque, VLZ-38).
> Este paquete **no es asesoría legal** ni se presenta a nadie como validado por abogados.

## Cómo se usa

- Los documentos `*-v1.md` de esta carpeta son **versiones operativas 1.0**: se firman o se aceptan
  tal cual, sin marcas de borrador. Se personalizan solo en los campos `[entre corchetes]`.
- Cada cambio futuro crea **v1.1, v1.2…** con fecha; los documentos ya firmados conservan su versión.
- Coherencia obligatoria: si una decisión del marketplace cambia (tarifas, evidencia, GPS), se
  actualizan aquí el mismo día. La fuente de verdad del negocio son `../PLAN.md` y `../BACKLOG.md`.

## Registro de riesgo asumido (decisión del fundador, 2026-10-28)

| Riesgo abierto a propósito | Por qué se asume | Mitigación sin abogado | Disparador para pagar revisión |
|---|---|---|---|
| Clasificación laboral de repartidores (reforma laboral de plataformas) | No hay presupuesto; el piloto es pequeño y local | Diseño anti-subordinación: sin horarios, sin exclusividad, rechazo libre, pago por entrega probada; acuerdo firmado que refleja esa realidad | Primeras ganancias, >15 repartidores, o primer reclamo laboral |
| Seguridad social / ARL del repartidor | Igual | Se pide afiliación vigente como independiente y SOAT al verificarlo; el acuerdo lo declara obligación suya | Igual que arriba |
| Protección de datos (Ley 1581) y GPS | Igual | Política de privacidad v1.0, GPS solo en entrega activa, retención 30 días, canal de derechos del titular | Antes de escalar a otra ciudad |
| Consumidor (Ley 1480): retracto, garantías, PQRS | Igual | Precio total antes de pagar, reclamos con evidencia y tiempos de respuesta publicados | Primer reclamo ante SIC o contracargo serio |
| Tributario (facturación de la comisión, retenciones) | Igual | El comercio factura su venta; VELZIA factura su comisión; contador del SaaS revisa lo básico | Al primer cierre contable con comisiones |

**Regla de la casa:** arriesgarse quedó escrito, fechado y firmado *aquí adentro*. Si un día hay un
problema, nadie podrá decir que no sabíamos; y nadie afuera fue engañado con sellos que no tenemos.

## Líneas rojas del piloto (ni con riesgo asumido se cruzan)

1. **Sin categorías reguladas**: nada de licores, medicamentos, tabaco ni productos que exijan
   licencia o verificación de edad. Comida y comercio común únicamente.
2. **VELZIA no custodia dinero de ventas**: el cliente paga al comercio (MP Connect); VELZIA solo
   recauda su comisión vía `marketplace_fee` y paga repartidores desde ahí.
3. **Nada que parezca empleo encubierto**: prohibido fijar horarios, exigir aceptación mínima,
   sancionar rechazos, imponer uniforme o exclusividad a repartidores.
4. **Lo ofrecido es lo pagado**: jamás se descuenta del pago aceptado por el repartidor.
5. **GPS con permiso y propósito**: solo durante entrega activa, visible para el repartidor, y se
   borra a los 30 días.

## Activación digital tipo iFood/DiDi (decisión del fundador: sin vueltas de papel)

La activación es **100% dentro de la aplicación** (tarea 1.9 del backlog), como lo hacen las
plataformas grandes, pensada para escalar a cientos o miles de altas sin complicarle la vida a nadie:

1. El comercio o repartidor completa sus datos en la app y sube sus documentos (identidad, RUT,
   licencia, SOAT, cuenta de pago, según el actor).
2. Se hace la **selfie de verificación** y el sistema cruza los datos: lectura de documentos,
   nombres coincidentes, selfie contra la foto del documento, vigencias al día.
3. Lee su documento v1.0 **en pantalla** y lo acepta con «Acepto y activo mi cuenta» + código de
   verificación (OTP). El sistema guarda el **paquete de evidencia**: cuenta, fecha/hora,
   dispositivo, versión y huella (hash) del documento aceptado, documentos cargados y resultado de
   cada validación.
4. Resultado: **activo**, u **observado** con el motivo exacto para que corrija y reintente desde su
   celular. Solo las excepciones llegan a revisión humana del operador — desde un panel.
5. El **PDF ya diligenciado queda como constancia descargable** del actor (el sistema puede estampar
   su firma dibujada al aceptar). **Nadie imprime, firma en papel, escanea ni sube documentos
   firmados**: ese camino viejo quedó descartado por lento y por débil (una firma escaneada se
   copia; este paquete de evidencia, no).

Esto es validación operativa con evidencia, no certificación notarial: si algún día un caso de alto
valor exige firma digital certificada, se añade como nivel extra sin cambiar el flujo.

## Checklist antes de la primera firma (Fase 4, tarea [4.2])

- [ ] Reemplazar todos los `[corchetes]` (razón social, NIT, ciudad, correos de contacto/PQRS).
- [ ] Verificar RUT y datos de facturación de la comisión con el contador actual del SaaS.
- [ ] Probar el flujo completo con 1 comercio y 1 repartidor amigos **desde su propio celular**:
      si algo no se entiende sin ayuda, se reescribe antes de abrir el registro a los demás.
- [ ] Intentar la revisión gratuita: consultorio jurídico universitario (Manizales) o Cámara de
      Comercio. Si se logra, este README registra fecha y quién lo miró.
- [ ] Separar de las primeras ganancias el presupuesto de revisión profesional **antes de escalar**.

## Preguntas cerradas para el día que haya abogado (llevar impresas)

1. ¿Nuestro acuerdo de repartidores + la operación real resisten una reclasificación laboral bajo la
   reforma de plataformas digitales? ¿Qué cambia en seguridad social y ARL?
2. ¿El GPS durante la entrega y su retención de 30 días cumplen la Ley 1581 con nuestra política?
   ¿Debemos inscribir bases de datos en el RNBD?
3. ¿La matriz de devoluciones (comida preparada sin retracto, no perecederos con retorno) es válida
   frente al Estatuto del Consumidor? ¿Tiempos de respuesta PQRS correctos?
4. ¿La comisión vía `marketplace_fee` de MP Connect y su facturación/retenciones están bien armadas?
5. ¿Qué cláusula nos falta para contracargos (chargebacks) de clientes?
