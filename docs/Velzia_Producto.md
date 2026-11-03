# Velzia ÔÇö Ficha de Producto

> **Origen:** rescatado de la rama `facotize-velz` (2026-06-13). Verificar contra el estado actual antes de citarlo.

## 1. ┬┐Qu├® problema resuelve Velzia?

Velzia es una **suite SaaS dual** para restaurantes que cubre **ingresos y egresos** en una sola plataforma:

### ­ƒì¢´©Å Ordenfox (Flask) ÔÇö Gesti├│n de pedidos en mesa
| Problema | Impacto |
|----------|---------|
| **P├®rdida de pedidos por WhatsApp** | Clientes env├¡an pedidos desordenados por chat, el personal se confunde, se pierden comandas |
| **Proceso manual de toma de pedidos** | Dependencia de libretas, WhatsApp desorganizado o sistemas POS caros |
| **Alta fricci├│n para pedidos digitales** | Men├║s digitales existentes requieren registro, app o navegaci├│n compleja |

### ­ƒôä Scanner IA (Next.js) ÔÇö Control de gastos
| Problema | Impacto |
|----------|---------|
| **Gastos desorganizados** | Due├▒os pierden el rastro de compras, insumos y gastos operativos |
| **Tickets extraviados** | Recibos f├¡sicos se pierden o terminan en un caj├│n |
| **Sin visibilidad financiera** | No hay forma f├ícil de ver en qu├® se gasta el dinero mes a mes |

**Propuesta de valor unificada:** Velzia cubre **ingresos** (pedidos en mesa v├¡a men├║ digital QR) y **egresos** (escaneo inteligente de gastos con IA) en un solo ecosistema, compartiendo DB, auth y sistema de tokens.

---

## 2. ┬┐A qui├®n va dirigido exactamente?

**Due├▒os y administradores de restaurantes PyMEs en Latinoam├®rica** que:
- Facturan entre 5 y 50 cubiertos diarios
- Hoy toman pedidos por WhatsApp o de forma verbal
- Quieren digitalizarse sin presupuesto para sistemas grandes (iFood, Rappi, POS caros)
- Necesitan **control de gastos** adem├ís de gesti├│n de pedidos
- No tienen equipo t├®cnico interno

**Perfil t├¡pico:** Restaurantes peque├▒os y medianos, cafeter├¡as, pizzer├¡as, comida r├ípida, emprendimientos gastron├│micos en LATAM.

---

## 3. ┬┐C├│mo funciona hoy paso a paso?

### ­ƒì¢´©Å Ordenfox ÔÇö Flujo de Pedidos (Flask + MySQL)
1. El cliente escanea un **c├│digo QR** en la mesa
2. Ve el **men├║ digital** en su celular (sin app, sin registro)
3. Navega por categor├¡as, productos y modificadores (ej. "sin cebolla", "tama├▒o grande")
4. Agrega al carrito y **realiza el pedido**
5. El pedido llega en **tiempo real** al dashboard del restaurante (BroadcastChannel + polling)
6. El restaurante confirma, prepara y entrega desde el dashboard (pending ÔåÆ confirmed ÔåÆ delivered)

### ­ƒôä Scanner IA ÔÇö Flujo de Gastos (Next.js + Prisma + MySQL)
1. El usuario inicia sesi├│n v├¡a Clerk (autenticaci├│n compartida con Ordenfox)
2. Toma una foto de un ticket/recibo o sube una imagen
3. **Google Vision API** extrae el texto bruto del ticket
4. **DeepSeek AI** estructura los datos: monto, comercio, fecha, categor├¡a, items
5. El sistema asigna **puntajes de confianza** (amountConfidence, itemsConfidence)
6. El usuario revisa, edita si es necesario y guarda el gasto
7. El gasto se categoriza autom├íticamente y se refleja en dashboards con gr├íficos (donut, tendencia mensual, gasto diario)

### ­ƒöù Integraci├│n entre ambos sistemas
- **Base de datos compartida** (`orderfox` MySQL) ÔÇö usuarios, tokens, planes
- **Autenticaci├│n unificada** ÔÇö Clerk + Flask JWT bridge
- **Sistema de tokens compartido** ÔÇö `ai_token_wallets` se usa en ambos lados
- **Registro unificado** ÔÇö Sign-up redirige a Flask (`/register?plan=trial`) que crea el usuario en ambos sistemas
- **Pagos centralizados** ÔÇö Recarga de tokens procesada via Flask (Mercado Pago)

---

## 4. ┬┐Qu├® tiene ya hecho y qu├® le falta?

### Ô£à Ordenfox (Flask) ÔÇö Funcionalidad de negocio completa
| Componente | Estado |
|------------|--------|
| Men├║ digital p├║blico responsive (m├│vil-first) | Ô£à |
| Dashboard web con pedidos en tiempo real | Ô£à |
| CRUD completo de productos, categor├¡as y modificadores | Ô£à |
| Autenticaci├│n Clerk OAuth + JWT + sesi├│n web | Ô£à |
| Sistema de suscripciones (7 d├¡as trial + 14 d├¡as gracia) | Ô£à |
| Pagos Mercado Pago | Ô£à |
| Rate limiting inteligente anti-spam | Ô£à |
| CSRF protection | Ô£à |
| Subida de im├ígenes a Cloudinary | Ô£à |
| Soporte PWA (sin service worker real implementado) | ÔÜá´©Å No funcional |
| Video presentaci├│n promocional | Ô£à |
| Tema oscuro autom├ítico | Ô£à |

### Ô£à Backend refactorizado ÔÇö Service Layer completo
| Componente | Archivo | Estado |
|------------|---------|--------|
| Auth service | `app/services/auth_service.py` (858 l├¡neas) | Ô£à |
| Order service | `app/services/order_service.py` | Ô£à |
| Product service | `app/services/product_service.py` | Ô£à |
| Category service | `app/services/category_service.py` | Ô£à |
| Dashboard service | `app/services/dashboard_service.py` | Ô£à |
| Public menu service | `app/services/public_menu_service.py` | Ô£à |
| Table service | `app/services/table_service.py` | Ô£à |
| Token service | `app/services/token_service.py` | Ô£à |

### Ô£à Frontend refactorizado ÔÇö M├│dulos extra├¡dos
| Antes (monolito) | Despu├®s (modular) | Reducci├│n |
|------------------|-------------------|-----------|
| `menu-public.js`: **657 l├¡neas** | orquestador de **147 l├¡neas** | -78% |
| `showToast` en 5+ archivos | `toast.js` unificado | Ô£à |
| 3 enfoques de fetch | `api-client.js` unificado | Ô£à |
| 132 `onclick` en templates | `event-delegation.js` centralizado | Ô£à |
| Image preview duplicado | `image-preview.js` compartido | Ô£à |

### Ô£à Scanner IA (Next.js) ÔÇö Completo
| Componente | Estado |
|------------|--------|
| Escaneo de tickets con Google Vision OCR | Ô£à |
| Estructuraci├│n con DeepSeek AI (monto, comercio, fecha, categor├¡a, items) | Ô£à |
| Sistema de confianza (confidence scores) | Ô£à |
| Dashboard con estad├¡sticas y 3 gr├íficos SVG (donut, tendencia, diario) | Ô£à |
| Gesti├│n de categor├¡as con presupuestos mensuales | Ô£à |
| Historial con b├║squeda, filtros y exportaci├│n CSV | Ô£à |
| Edici├│n de gastos con visor de ticket original | Ô£à |
| Sistema de tokens (consumo por scan + recarga Mercado Pago) | Ô£à |
| Plan Elite (scans ilimitados) | Ô£à |
| Animaciones Framer Motion | Ô£à |
| Tema oscuro completo | Ô£à |

### Ô£à Tests implementados
| Archivo | Lo que prueba |
|---------|---------------|
| `tests/conftest.py` | Fixtures, app factory, test DB |
| `tests/test_subscription.py` | L├│gica de suscripciones (trial, grace, expired, active) |
| `tests/test_rate_limiter.py` | Rate limiting inteligente |
| `tests/test_image_handler.py` | Subida y manejo de im├ígenes |

### ÔØî Lo que falta / mejorar
| Pendiente | Prioridad |
|-----------|-----------|
| **Pruebas E2E** para flujo cr├¡tico QR ÔåÆ men├║ ÔåÆ carrito ÔåÆ checkout | ­ƒƒí Media |
| **Tests del Scanner IA (Next.js)** ÔÇö 0 tests en ese proyecto | ­ƒƒí Media |
| **Panel de an├ílisis de ventas** en Ordenfox | ­ƒƒí Media |
| **Gesti├│n de mesas** (asignar QR por mesa) | ­ƒƒí Media |
| **Multi-sucursal** para una misma cuenta | ­ƒƒí Media |
| **Notificaciones push** | ­ƒƒó Baja |
| **App m├│vil nativa / APK** (en progreso seg├║n commits) | ­ƒƒó Baja |
| **Integraci├│n con servicios de delivery** (PedidosYa, iFood, Rappi) | ­ƒƒó Baja |
| **Impresi├│n autom├ítica de comandas** | ­ƒƒó Baja |
| **Migrar `onclick` restantes** en templates ÔåÆ `data-action` + event delegation | ­ƒƒí Media |
| **Unificar `menu_public.html`** para que herede de `public_base.html` | ­ƒƒí Media |

---

## 5. ┬┐Qu├® lo hace diferente de otros sistemas?

| Aspecto | Velzia | Competidores t├¡picos |
|---------|--------|----------------------|
| **Cobertura** | **Ingresos + Egresos** (men├║ QR + esc├íner IA de gastos) en un sistema | Solo pedidos o solo contabilidad |
| **Costo** | SaaS directo, prueba gratis, sin comisiones por pedido | Comisiones 15-30% o licencias caras |
| **Scanner IA** | Google Vision + DeepSeek AI estructuran tickets autom├íticamente | Ning├║n men├║ QR lo ofrece |
| **Canales de pedido** | QR directo, sin registro para el cliente | App propia con registro obligatorio |
| **Arquitectura** | Flask + Next.js integrados, misma DB, auth unificada | Generalmente monol├¡ticos o completamente separados |
| **Conectividad** | 100% online ÔÇö no funciona sin internet | Dependencia total de conexi├│n |
| **Propiedad de datos** | El restaurante tiene su propio slug y QR f├¡sico | Dependencia del marketplace |
| **Calidad de c├│digo** | Service layers, m├│dulos JS, tests unitarios ÔÇö post-refactor | Var├¡a |

**Diferenciador clave:** Velzia es la **├║nica plataforma que unifica el ciclo completo del restaurante**: c├│mo los clientes piden (QR ÔåÆ men├║ ÔåÆ pedido) y c├│mo el due├▒o controla sus gastos (foto ÔåÆ IA ÔåÆ categorizado ÔåÆ dashboard). Todo en un solo ecosistema, sin comisiones por pedido.

---

## 6. ┬┐En qu├® etapa est├í el proyecto?

### ­ƒƒó **MVP+ pulido ÔÇö Listo para producci├│n (con deuda menor)**

| Indicador | Detalle |
|-----------|---------|
| **Ordenfox (Flask)** | Core loop completo. Service layer implementado. C├│digo modularizado. |
| **Scanner IA (Next.js)** | Pipeline OCRÔåÆDeepSeek completo. Dashboards, gr├íficos, exportaci├│n. |
| **Integraci├│n** | DB compartida, auth Clerk+JWT bridge, pagos centralizados. |
| **Refactor backend** | **Completado** ÔÇö 8 servicios, rutas simplificadas, eliminaci├│n de duplicaci├│n masiva. |
| **Refactor frontend** | **Completado** ÔÇö `menu-public.js` de 657ÔåÆ147 l├¡neas, `toast.js`, `api-client.js`, `event-delegation.js`. |
| **Tests** | **Implementados** ÔÇö subscription, rate limiter, image handler. Faltan E2E y tests de Next.js. |
| **Base de datos** | MySQL con migraciones Alembic (Flask) + Prisma (Next.js). Migraci├│n de datos legacy completada. |
| **Pagos** | Mercado Pago integrado. Recarga de tokens y suscripciones. |
| **Hosting** | Configurado para producci├│n (WhiteNoise, Gunicorn, URLs en .env). |

**Conclusi├│n:** El producto es **funcional de punta a punta y est├í refactorizado**. Un due├▒o de restaurante puede hoy registrar su negocio, recibir pedidos en tiempo real, escanear gastos con IA y ver dashboards financieros ÔÇö todo desde un panel unificado. La deuda t├®cnica principal est├í resuelta (service layer, modularizaci├│n JS, tests). Quedan mejoras menores (E2E, multi-sucursal, push notifications).

---

*Documento actualizado el 2026-06-10 ÔÇö incluye an├ílisis de `Orderfox` (Flask) + `Receipt-Scanner-AI` (Next.js). Refactor backend y frontend completados en junio 2026.*