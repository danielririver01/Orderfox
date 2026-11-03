# Arquitectura General ÔÇö Velzia

> **Origen:** rescatado de la rama `facotize-velz` (2026-06-13). Verificar contra el estado actual antes de citarlo.

> **Versi├│n:** 1.0 | **Fecha:** 2026-06-10

## Diagrama de Alto Nivel

```mermaid
graph TB
    subgraph "Clientes"
        C[Cliente en Mesa]
        M[App M├│vil / API]
    end

    subgraph "Velzia - Ordenfox Flask"
        FL[Flask App<br/>:5000]
        SRV[Service Layer<br/>8 servicios]
        DB[(MySQL<br/>orderfox)]
        TM[Templates Jinja2]
    end

    subgraph "Velzia - Scanner IA Next.js"
        NX[Next.js App<br/>:3000]
        PR[Prisma ORM]
        CL[Clerk Auth]
    end

    subgraph "Servicios Externos"
        CV[Google Vision API]
        DS[DeepSeek AI]
        MP[Mercado Pago]
        CK[Clerk OAuth]
        CN[Cloudinary]
    end

    C -- QR Code --> FL
    C -- HTTPS --> NX
    M -- JWT --> FL
    
    FL -- Service Layer --> SRV
    SRV -- SQLAlchemy --> DB
    NX -- Prisma --> DB
    
    NX -- REST --> FL
    FL -- S2S x-api-key --> NX
    
    FL -- Uploads --> CN
    FL -- Payments --> MP
    FL -- Email --> Gmail SMTP
    
    NX -- OCR --> CV
    NX -- Structuring --> DS
    NX -- Auth --> CK
    FL -- Auth --> CK

    style FL fill:#f97316,color:#fff
    style NX fill:#7c3aed,color:#fff
    style DB fill:#2563eb,color:#fff
    style CK fill:#000,color:#fff
```

## Stack Tecnol├│gico

| Capa | Ordenfox (Flask) | Scanner IA (Next.js) |
|------|-----------------|---------------------|
| **Framework** | Flask 3.x | Next.js 15 (App Router) |
| **Lenguaje** | Python 3 | TypeScript 5 |
| **Frontend** | Jinja2 + Vanilla JS | React 19 + Tailwind v4 |
| **ORM** | SQLAlchemy + Alembic | Prisma 7 |
| **BD** | MySQL 8 (pymysql) | MySQL 8 (MariaDB adapter) |
| **Auth** | Clerk + JWT + Sesi├│n | Clerk |
| **Pagos** | Mercado Pago SDK | Proxy via Flask |
| **OCR** | ÔÇö | Google Vision API |
| **AI** | ÔÇö | DeepSeek API |
| **Im├ígenes** | Cloudinary | Local uploads |
| **Jobs** | APScheduler | ÔÇö |
| **Rate Limit** | Flask-Limiter | ÔÇö |

## Flujo de Datos entre Apps

```mermaid
sequenceDiagram
    participant Browser
    participant NextJS as Scanner IA (Next.js)
    participant Flask as Ordenfox (Flask)
    participant DB as MySQL
    participant Clerk
    participant MP as Mercado Pago

    Note over Browser,Flask: REGISTRO
    Browser->>NextJS: /sign-up
    NextJS->>Browser: Redirect a Flask /register
    Browser->>Flask: Registro + plan
    Flask->>DB: Crea Restaurant + User + TokenWallet
    Flask->>Browser: JWT + redirect a /flask-auth
    Browser->>NextJS: /flask-auth?flask_token=xxx
    NextJS->>Clerk: signIn.create(email_code)
    Browser->>Clerk: Verifica c├│digo
    Clerk->>Browser: Sesi├│n iniciada
    Browser->>NextJS: /dashboard

    Note over Browser,Flask: PAGO TOKENS
    Browser->>NextJS: Compra tokens
    NextJS->>Flask: POST /api/tokens/topup/initiate (x-api-key)
    Flask->>MP: Crea preferencia de pago
    MP->>Flask: Webhook (pago confirmado)
    Flask->>DB: Acredita tokens extra
    Flask->>Browser: Redirect a callback
    Browser->>NextJS: Refresca wallet

    Note over Browser,Flask: ESCANEO GASTO
    Browser->>NextJS: Sube foto ticket
    NextJS->>Google Vision: OCR (texto bruto)
    NextJS->>DeepSeek: Estructura datos
    NextJS->>DB: Guarda expense (velzia_expense)
    NextJS->>Browser: Resultado
```

## Estructura de Directorios

```
/Orderfox/                          # Flask App
Ôö£ÔöÇÔöÇ app/
Ôöé   Ôö£ÔöÇÔöÇ routes/                     # 16 blueprints (web + API)
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ auth.py                 # Web auth (login, register, payment)
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ dashboard.py            # Dashboard web
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ categories.py           # CRUD categor├¡as web
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ products.py             # CRUD productos web
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ orders.py               # Gesti├│n pedidos web
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ public.py               # Men├║ p├║blico (QR)
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ menu.py                 # B├║squeda p├║blica
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ tables.py               # Mesas web
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ tokens.py               # API tokens (JWT/session/api-key)
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ api_auth.py             # API auth (JWT)
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ api_dashboard.py        # API dashboard
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ api_categories.py       # API categor├¡as
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ api_products.py         # API productos
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ api_orders.py           # API pedidos
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ api_public.py           # API men├║ p├║blico
Ôöé   Ôöé   ÔööÔöÇÔöÇ api_tables.py           # API mesas
Ôöé   Ôö£ÔöÇÔöÇ services/                   # Service layer (8 m├│dulos)
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ auth_service.py
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ order_service.py
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ product_service.py
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ category_service.py
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ dashboard_service.py
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ public_menu_service.py
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ table_service.py
Ôöé   Ôöé   ÔööÔöÇÔöÇ token_service.py
Ôöé   Ôö£ÔöÇÔöÇ models.py                   # SQLAlchemy ORM
Ôöé   Ôö£ÔöÇÔöÇ utils/
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ subscription.py         # Planes, l├¡mites, features
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ jwt_auth.py             # Decoradores JWT
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ auth.py                 # Decoradores sesi├│n
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ rate_limiter.py         # Anti-spam
Ôöé   Ôöé   ÔööÔöÇÔöÇ image_handler.py        # Cloudinary uploads
Ôöé   Ôö£ÔöÇÔöÇ extensions.py               # Mail + APScheduler
Ôöé   Ôö£ÔöÇÔöÇ csrf.py                     # CSRFProtect
Ôöé   ÔööÔöÇÔöÇ tasks.py                    # Jobs programados
Ôö£ÔöÇÔöÇ template/                       # Jinja2 templates
ÔööÔöÇÔöÇ tests/                          # Tests Python

/Receipt-Scanner-AI/                # Next.js App
Ôö£ÔöÇÔöÇ src/
Ôöé   Ôö£ÔöÇÔöÇ app/
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ page.tsx                # Landing
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ layout.tsx              # Root layout
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ middleware.ts           # Clerk middleware
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ dashboard/              # Dashboard pages
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ flask-auth/             # JWT bridge
Ôöé   Ôöé   ÔööÔöÇÔöÇ api/                    # API routes
Ôöé   Ôö£ÔöÇÔöÇ actions/
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ ocr.ts                  # Pipeline escaneo
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ expenses.ts             # CRUD gastos
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ categories.ts           # CRUD categor├¡as
Ôöé   Ôöé   Ôö£ÔöÇÔöÇ auth.ts                 # Verificaci├│n usuario
Ôöé   Ôöé   ÔööÔöÇÔöÇ services/
Ôöé   Ôöé       Ôö£ÔöÇÔöÇ ocrService.ts       # Google Vision
Ôöé   Ôöé       Ôö£ÔöÇÔöÇ aiStructuring.ts    # DeepSeek
Ôöé   Ôöé       ÔööÔöÇÔöÇ tokenService.ts     # Tokens
Ôöé   Ôö£ÔöÇÔöÇ components/                 # React components
Ôöé   ÔööÔöÇÔöÇ lib/                        # Prisma, Cloudinary, etc.
Ôö£ÔöÇÔöÇ prisma/
Ôöé   ÔööÔöÇÔöÇ schema.prisma               # Data model
ÔööÔöÇÔöÇ scripts/                        # Migraciones DB
```

## Sistema de Autenticaci├│n (Dual)

```mermaid
graph LR
    subgraph "Web Browser"
        S[Session Cookie]
    end
    subgraph "Mobile / API Client"
        J[JWT Token]
    end
    subgraph "Scanner IA Next.js"
        C[Clerk Session]
    end
    subgraph "Server-to-Server"
        K[x-api-key Header]
    end

    S -->|login_required| FL[Flask Routes]
    J -->|jwt_login_required| FL
    C -->|API call| AP[API Routes]
    K -->|SERVICE_API_KEY| TO[/api/tokens/*]

    FL -->|flexible_login_required| API[API Categories<br/>accepts both]
```

## Planes y L├¡mites

| Plan | Precio/mes | Productos | QR | Mesas | Modificadores | Estado | Tokens AI |
|------|-----------|-----------|-----|-------|--------------|--------|-----------|
| Trial | Gratis (7d) | Ôê× | Ô£à | Ô£à | Ô£à | Ô£à | 10 |
| Emprendedor | $30,000 COP | 25 | Ô£à | ÔØî | ÔØî | ÔØî | 150 |
| Crecimiento | $40,000 COP | 100 | Ô£à | Ô£à | ÔØî | Ô£à | 500 |
| Elite | $50,000 COP | Ôê× | Ô£à | Ô£à | Ô£à | Ô£à | 3000 |

**Per├¡odo de gracia:** 14 d├¡as post-vencimiento (solo lectura, no CRUD).

---

*Documento mantenido en /docs/ARCHITECTURE.md*