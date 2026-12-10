"""
app/models/ — Paquete de modelos SQLAlchemy dividido por dominio.

Uso: from app.models import db, User, Restaurant, ...
     from app.models import db as _db  (conftest pattern)
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

from .core import AwareDateTime, Restaurant, User, Category, Product, Modifier, Table  # noqa: F401, E402
from .orders import Order, OrderItem, OrderEvent, OrderCounter  # noqa: F401, E402
from .cash import CashRegister  # noqa: F401, E402
from .ai import CopilotConversation, CopilotMessage, CopilotMemory, CopilotBusinessEvent, AILlmCall, PlatformBenchmark  # noqa: F401, E402
from .tokens import AITokenWallet, AITokenTransaction  # noqa: F401, E402
from .rewards import (  # noqa: F401, E402
    PreRegistration, TrialHistory, Expense,
    RewardClaim, UserAchievement, Streak, DiscountCoupon,
)
from .reservations import Reservation, ReservationSettings  # noqa: F401, E402
from .marketplace import (DeliveryZone, MarketplaceCategory, RestaurantMarketplaceCategory, PushDevice,
                           Customer, CustomerAddress, BusinessHour,
                           MarketplaceModerationEvent)  # noqa: F401, E402
from .support import SupportRequest  # noqa: F401, E402

from .merchant_dossier import MerchantDossier, MerchantDossierDocument  # noqa: F401, E402
from .merchant_exception import MerchantException  # noqa: F401
from .pilot_configuration import CommissionRule, DeliveryTariffRule, MarketplaceOperatingVersion  # noqa: F401
from .pilot_configuration import OperatingPublication  # noqa: F401
from .mp_connect import MPCredential, MPConnection, MPOAuthAttempt, MPConnectionEvent  # noqa: F401
from .marketplace_payment import MarketplacePayment, PaymentEvent, LedgerEntry  # noqa: F401
from .mp_payment_binding import MPPaymentBinding  # noqa: F401
from .mp_preference import MPPreferenceAttempt  # noqa: F401
from .mp_preference_recovery import MPPreferenceRecovery, MPPreferenceRecoveryEvent  # noqa: F401
from .mp_preference_revocation import MPPreferenceRevocation, MPPreferenceRevocationEvent  # noqa: F401
from .mp_payment_proof import MPPaymentPreferenceProof  # noqa: F401
