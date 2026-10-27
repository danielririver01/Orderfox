# GUIDE-10 — Arquitectura Core Multi-Vertical (base de frubber)

> **Rescate de arquitectura (2026-10-22).** El experimento **Velzia Verduras**
> se canceló y la rama `feature/verduras` se borró. La rama completa vive en
> el tag permanente `archive/verduras-arquitectura` (y en
> `origin/feature/verduras`). Este documento destila **lo único reutilizable**:
> la arquitectura del core multi-vertical, que es la base sobre la que se
> construye **frubber** (reemplazo del módulo verduras).
>
> **Regla de lectura:** todo lo que aquí figura como "core" es infraestructura
> de Producto SaaS (tenants, registro, suscripción, auth de módulos). El
> dominio de verduras (lotes, peso, báscula, merma, POS verde) fue decisión de
> producto descartada y **no** forma parte de la base de frubber.

---

## 1. Panorama de la arquitectura

```
┌─────────────────────────────────────────────────────────────────────┐
│                        DB COMPARTIDA (canal de integración)          │
│   businesses · restaurants · users · subscription · <modulo>_*      │
└──────────┬──────────────────────────────┬───────────────────────────┘
           │                              │
┌──────────▼──────────┐        ┌──────────▼────────────────────────┐
│  CORE Flask :5000   │        │  MÓDULO vertical Flask :5100+      │
│  (velzia core)      │◄──────►│  (frubber — factory propia)        │
│  · auth/billing     │ tokens │  · su dominio propio               │
│  · registro full    │ 1-uso  │  · login propio (UI y credencial)  │
│  · Copilot VZ único │  DB    │  · suite de tests separada         │
│  · dueño de esquema │        │                                    │
└─────────────────────┘        └────────────────────────────────────┘
                       Astro :4321 (menú público core)
```

- **Cada vertical es una app Flask separada** dentro del monorepo: factory
  propia (`módulo/app_factory.py`), settings propias (leen el `.env` de la
  raíz), blueprints propios, suite de tests propia e independiente.
- **La integración principal es la DB compartida.** No hay microservicios ni
  HTTP interno: core y módulo leen/escriben el mismo metadata SQLAlchemy.
- **Core es dueño del esquema compartido** (`businesses` incluida); el módulo
  solo crea tablas `<modulo>_*`.

## 2. Puente Business ↔ Restaurant (expand-contract)

`app/models/business.py` — La tabla `businesses` es la **raíz del tenant
multi-vertical**. Dos poblaciones de tenants conviven en la misma PK:

| Población | Origen | ID |
|---|---|---|
| Espejos de restaurantes | listeners ORM automáticos | mismo ID que `restaurants` (`< 1.000.000`) |
| Verticales directos | `Business.create_direct()` | banda reservada `>= 1_000_000` |

Invariante clave: **`businesses.id == restaurants.id` para los espejos** — las
FKs `restaurant_id` existentes siguen válidas sin migración masiva, y el código
nuevo NUNCA crea FKs nuevas hacia `restaurants` (usar `Business`/`business_id`).

```python
# Esenciales de app/models/business.py
DIRECT_VERTICAL_ID_FLOOR = 1_000_000

class Business(db.Model):
    __tablename__ = 'businesses'
    id, vertical, name, slug, is_active          # identidad del tenant
    owner_user_id   -> users.id                  # dueño (User de core)
    plan_type, subscription_expires_at           # suscripción a nivel tenant
    subscription_state, dormant_at               # ciclo de vida SaaS
    has_used_trial, whatsapp_phone               # trial SaaS + WhatsApp registro
    pos_setup_token, pos_sso_token(+expires_at)  # tokens de UN SOLO USO

# Verticales directo: verduras, delivery, farmacia... (nunca 'restaurant')
Business.create_direct_vertical(vertical, name, slug, owner_user_id,
                                plan_type='trial', trial_days=60)
```

**Listeners del puente** (registrados al importar `app.models`): cada
`Restaurant` nuevo nace con su Business espejo (mismo ID); renombrar/
desactivar se refleja; borrar el restaurante borra su espejo. Sin FK: puente
manual vía `connection` del flush (mismo commit/rollback).

⚠️ **Gotchas:**
- UPDATE/DELETE por **SQL crudo** contra `restaurants` bypassa el puente — usar ORM.
- `create_direct()` usa `MAX(id)+1` (susceptible a carrera a gran escala; la
  PK única falla ruidoso, no corrompe datos — migrar a sequence si hace falta).

## 3. Registro multi-vertical — UN solo funnel, en core

`app/services/business_registration.py`:

- **La suscripción, el trial y la cuenta User son del SaaS completo**, no del
  módulo. Core es el que crea tenants; **el módulo jamás crea tenants** —
  su contrato es "me llegan `Business` ya creados con mi vertical"
  (validado por `require_business()`).
- **Trial único compartido:** `TrialHistory` (email + teléfono) es la MISMA
  tabla para todos los verticales — nadie lo cobra dos veces cambiando de
  vertical (`check_trial_eligibility`).
- Reusa los patrones exactos de `AuthService`: slug normalizado + tabla
  `RESERVED_SLUGS` + sufijo incremental; welcome email no bloqueante.
- Alta completa: `Business.create_direct_vertical()` → **trial 60 días**,
  `is_active=True` + `has_used_trial=True` (plan pago: `is_active=False`
  hasta registrar el pago) → devuelve `(business, setup_token)`.

**Roles distintos por superficie:** el dueño tiene cuenta User de core
(email+password: billing, Copilot VZ); el operador del POS del módulo usa el
login propio del módulo (slug + PIN).

## 4. Suscripción — la máquina de estados vive en core, el módulo solo pregunta

`app/utils/subscription.py`:

- Fuente de verdad por tenant: <code>get_business_subscription_status(business)</code>.
- Estados del Business vertical: `trial → active → grace_period → expired`
  y lifecycle `active | dormant | cancellation_pending` (preserva datos, nunca borrar).
- El módulo **no decide** cuándo expira un plan (ver §6: `get_subscription_status`).
- Scheduler: `manage_subscription_lifecycle` (3 AM en core) marca cuentas
  inactivas como `dormant` sin borrar datos.

## 5. Tokens de un solo uso para integración cross-app

Dos tokens de un solo uso en `businesses` (DB compartida = canal de
integración), emitidos por core y consumidos/limpiados por el módulo:

| Token | Para qué | Mecanismo |
|---|---|---|
| `pos_setup_token` | Onboarding del POS tras el registro (el dueño elige PIN + WhatsApp) | URL `GET/POST /pos/setup/<slug>/<token>`; muere al usarse (comparación en tiempo constante) |
| `pos_sso_token` | Handoff Mundos → POS: saltar del dashboard core al POS sin re-loguearse | Token con expiración corta; **solo uno vivo a la vez** (mintear reemplaza el anterior) |

## 6. Contrato de módulo (lo que respeta frubber)

### 6.1 `extensions.py` — la `db` es LA de core

```python
# módulo/extensions.py — re-export, JAMÁS instanciar otro SQLAlchemy()
from app.models import db  # noqa: F401

def _only_module_tables(obj, name, type_, reflected, compare_to) -> bool:
    if type_ == 'table':
        return (name or '').startswith('frubber_')   # solo tablas del módulo
    return True

migrate = Migrate(version_table='alembic_version_frubber',
                  include_object=_only_module_tables)
csrf = CSRFProtect()
```

Compartir `db` permite: models de core y módulo en el mismo metadata,
listeners del puente corriendo en este proceso, un solo `create_all`/`migrate`.

### 6.2 Migraciones encadenadas separadas en la MISMA DB

- Cadena **propia** del módulo: `version_table='alembic_version_frubber'`.
- Filter `include_only`: un autogenerate del módulo **nunca** toca tablas de
  core, y el `env.py` de core excluye las tablas del módulo de SU autogenerate.
- Si alguien corre `flask db` desde el módulo sin directorio propio: **fallo
  ruidoso**, nunca ejecutar por accidente las migraciones de core.

### 6.3 `context.py` — PUNTO ÚNICO de contacto tenant

`módulo/services/context.py`: todo el módulo obtiene su tenant vía
`get_business()` / `require_business()` — NUNCA consulta `Business` directo.

```python
def require_business(business_id) -> Business:
    # - BusinessNotFoundError: no existe
    # - BusinessNotVegetalError: es otro vertical (p. ej. espejo restaurante)
    #   o is_active=False
    ...

def ensure_business_active(business):
    """Valida que el tenant pueda operar HOY (delega en la máquina de
    estados de core). Levanta BusinessInactiveError(status)."""
```

> **Por qué un punto único:** si frubber se extrae a repo propio algún día,
> **solo ese archivo pasa de SQLAlchemy directo a cliente HTTP de la API de
> core** — el resto del módulo no se entera.

### 6.4 `app_factory.py` — factory propia y simétrica a `create_app()`

- Config desde objeto propio (lee `.env` de la raíz) + `WTF_CSRF_CHECK_DEFAULT=False`
  + **guard manual de CSRF** (mismo criterio: CSRF en formularios con sesión
  del dashboard; `/api/*` va con `x-api-key` y queda fuera).
- Importar `app.models` explícitamente (registra owners del metadata).
- Blueprints propios (`health`, negocio, dominio del vertical, dashboard).
- Errorhandlers JSON (`success/error_code`, igual que core).
- Healthchecks: `/` identifica módulo+versión, `/health` liveness+DB,
  `/health/core-bridge` diagnóstico del puente.

**Regla:** el módulo no registra schedulers (core los dueños) ni migraciones
globales.

### 6.5 Auth de módulo — REGLA anti-duplicación

Cada vertical tiene SU login propio (UI y credencial son decisión de
producto) pero **la lógica no se copia**. Patrón de referencia
(`pos_auth.py`): PIN hasheado con werkzeug, lockout (5 intentos → 10 min),
sesión firmada + CSRF, mensajes genéricos sin filtrar datos.

Cuando exista el módulo #2, extraer el patrón común a `modules_common/auth.py`
y que ambos módulos lo consuman; el #3+ nace sobre el kit. La
`SERVICE_API_KEY` (server-to-server: core → módulo para `pos-pin` etc.)
**jamás llega al navegador**.

### 6.6 Copilot VZ — único, en core

Los módulos **nunca construyen copilotos propios**: se conectan al de core
por `business_id` (`ai_events`, histórico de conversaciones con
`business_id`). El roadmap puede MEJORAR el Copilot existente, jamás clonarlo.

## 7. Cadena de migraciones `businesses` (core)

En `migrations/versions/` (rama archivada): `a1f6e3d2b4c5` (tabla),
`b2e4c6a8d0f2` (owner + suscripción), `c4c47adbb493` / `d4e6f8a0b2c3`
(lifecycle), `c7d9e1f2a3b4` (pos_sso), `c9d4e5f6a7b8` (business_events
Copilot), `e1f2a3b4c5d6` (business_id en conversaciones), `e5f7a9b1c3d4`
(whatsapp).

## 8. Cómo construir frubber sobre esta base

| Paso | Acción |
|---|---|
| 1 | Trasladar a main (o al repo de frubber) las piezas core: `app/models/business.py`, `app/services/business_registration.py`, util de suscripción de Business, migraciones `businesses` + tests guardian (business_bridge / business_registration / business_subscription). Vienen del tag `archive/verduras-arquitectura`. |
| 2 | Crear `frubber/` como módulo del monorepo (o repo aparte que conecte a core): copiar el ESQUELETO del módulo solo — `app_factory.py`, `extensions.py` (cambiar `verduras_*`→`frubber_*`, `alembic_version_verduras`→`alembic_version_frubber`), `run.py`, `settings.py`, `context.py` (cambiar el filter a `vertical == 'frubber'`), health. |
| 3 | Olvidar el dominio verduras: lotes/costo por peso, báscula (pyserial), merma, alertas de rotación, POS verde, WhatsApp companion. **Eso no trasladar.** |
| 4 | Reusar el flujo completo de tokens (setup + SSO), el funnel de registro (renombrar `/register/<vertical>` hacia frubber) y las pruebas del mismo estilo (guardian: bridge, trial compartido, anti-doble-trial). |

## 9. Referencias

- **Tag con el código completo:** `archive/verduras-arquitectura`
  (`git show archive/verduras-arquitectura:app/models/business.py`,
  `:verduras/README.md`, `:docs/05-MUNDOS/…`).
- Contrato de módulo detallado: `verduras/README.md` (en el tag).
- Monstración de mundos y puentes: `docs/05-MUNDOS/01..06` (en el tag).
 Tests guardian de la arquitectura: `tests/test_business_bridge.py`,
 `test_business_registration.py`, `test_business_subscription.py` (en el tag).
