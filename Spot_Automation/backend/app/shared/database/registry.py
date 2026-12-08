from app.features.automation.models import (
    AutomationCycle,
    AutomationCyclePair,
    AutomationInstance,
)
from app.features.exchanges.models import (
    ExchangeAccount,
    ExchangeConnectionLog,
    ExchangeCredential,
    ExchangeProvider,
)
from app.features.market_data.models import MarketCandleRecord, PairTimeframeStatus
from app.features.notifications.models import Notification
from app.features.subscriptions.models import (
    SubscriptionInstallment,
    SubscriptionInvoice,
    SubscriptionPayment,
    SubscriptionPlan,
    UserSubscription,
)
from app.features.trading.models import (
    MarketAnalysisResult,
    OpenPosition,
    PositionExit,
    TradeExecution,
    TradeOrder,
    TradingDecisionModel,
    TradingPair,
    WorkflowRun,
)
from app.features.users.models import (
    UserAccount,
    UserManagementLog,
    UserPreference,
    UserProfile,
    UserRole,
)

MODELS = (
    TradingPair,
    MarketCandleRecord,
    PairTimeframeStatus,
    WorkflowRun,
    MarketAnalysisResult,
    TradingDecisionModel,
    TradeExecution,
    TradeOrder,
    OpenPosition,
    PositionExit,
    UserRole,
    UserProfile,
    UserAccount,
    UserPreference,
    UserManagementLog,
    SubscriptionPlan,
    SubscriptionInstallment,
    UserSubscription,
    SubscriptionPayment,
    SubscriptionInvoice,
    ExchangeProvider,
    ExchangeAccount,
    ExchangeCredential,
    ExchangeConnectionLog,
    AutomationInstance,
    AutomationCycle,
    AutomationCyclePair,
    Notification,
)
