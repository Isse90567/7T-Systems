from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, ResourceResourceNotFoundError, ValidationError
from app.core.security import UserContext, require_own_or_admin
from app.features.subscriptions.models import (
    SubscriptionInstallment,
    SubscriptionInvoice,
    SubscriptionPayment,
    SubscriptionPlan,
    UserSubscription,
)
from app.features.subscriptions.repositories import SubscriptionRepository
from app.features.subscriptions.schemas import (
    ChangePlanRequest,
    InstallmentCreate,
    InstallmentSchema,
    InvoiceSchema,
    PaymentInstructionRequest,
    PaymentListItem,
    PaymentSchema,
    PaymentVerifiedSchema,
    PaymentVerifyRequest,
    PlanCreateRequest,
    PlanSchema,
    PlanStatusRequest,
    PlanUpdateRequest,
    RefundResponse,
    SubscriptionCreateRequest,
    SubscriptionHistorySchema,
    SubscriptionMeSchema,
    SubscriptionSchema,
    SubscriptionStatusSchema,
)
from app.infrastructure.bsc.verifier import BscUsdtVerifier, PaymentVerificationError


class SubscriptionService:
    def __init__(self, db: Session) -> None:
        self.repo = SubscriptionRepository(db)

    def list_plans(self, active_only: bool = False) -> list[PlanSchema]:
        return [self._plan_schema(plan) for plan in self.repo.list_plans(active_only)]

    def get_plan(self, plan_id: str) -> PlanSchema:
        plan = self.repo.get_plan(plan_id)
        if plan is None:
            raise ResourceResourceNotFoundError("Subscription plan not found.")
        return self._plan_schema(plan)

    def create_plan(self, payload: PlanCreateRequest) -> PlanSchema:
        plan = self.repo.save(
            SubscriptionPlan(
                name=payload.name,
                description=payload.description,
                monthly_price=payload.monthly_price,
                currency=payload.currency,
                duration_days=payload.duration_days,
                network=payload.network,
                is_active=True,
            )
        )
        installments = payload.installments or [
            InstallmentCreate(part=part, duration_days=10, amount=Decimal("5.00000000"))
            for part in (1, 2, 3)
        ]
        if not installments:
            raise ValidationError("A plan requires installments.")
        for item in installments:
            self.repo.save(
                SubscriptionInstallment(
                    plan_id=plan.id,
                    installment_number=item.part,
                    amount=item.amount,
                    duration_days=item.duration_days,
                )
            )
        return self._plan_schema(plan)

    def update_plan(self, plan_id: str, payload: PlanUpdateRequest) -> PlanSchema:
        plan = self._get_plan_or_404(plan_id)
        if payload.name is not None:
            plan.name = payload.name
        if payload.description is not None:
            plan.description = payload.description
        if payload.monthly_price is not None:
            plan.monthly_price = payload.monthly_price
        if payload.duration_days is not None:
            plan.duration_days = payload.duration_days
        if payload.network is not None:
            plan.network = payload.network
        self.repo.save(plan)
        return self._plan_schema(plan)

    def set_plan_status(self, plan_id: str, payload: PlanStatusRequest) -> PlanSchema:
        plan = self._get_plan_or_404(plan_id)
        plan.is_active = payload.status == "ACTIVE"
        self.repo.save(plan)
        return self._plan_schema(plan)

    def start_subscription(
        self, user_id: str, payload: SubscriptionCreateRequest
    ) -> SubscriptionSchema:
        plan = self._get_plan_or_404(payload.plan_id)
        if not plan.is_active:
            raise ValidationError("Subscription plan is not active.")
        if self.repo.get_active_subscription(user_id):
            raise ConflictError("User already has an active subscription.")
        installments = self.repo.get_installments(plan.id)
        if not installments:
            raise ValidationError("Subscription plan has no installments.")

        now = datetime.now(UTC)
        subscription = self.repo.save(
            UserSubscription(
                user_id=user_id,
                plan_id=plan.id,
                subscription_status="PENDING_PAYMENT",
                current_installment=1,
                installments_paid=0,
                start_date=now,
                end_date=now,
            )
        )
        for index, installment in enumerate(installments):
            self.repo.save(
                SubscriptionInvoice(
                    subscription_id=subscription.id,
                    user_id=user_id,
                    installment_number=installment.installment_number,
                    amount=installment.amount,
                    currency=plan.currency,
                    invoice_status="PENDING",
                    due_date=now + timedelta(days=10 * index),
                )
            )
        return SubscriptionSchema(
            subscription_id=subscription.id,
            plan_id=subscription.plan_id,
            status=subscription.subscription_status,
        )

    def get_my_subscription(self, user_id: str) -> SubscriptionMeSchema:
        subscription = self.repo.get_active_subscription(user_id)
        if subscription is None:
            subscription = self.repo.get_latest_subscription(user_id)
        if subscription is None:
            raise ResourceResourceNotFoundError("Subscription not found.")
        plan = self._get_plan_or_404(subscription.plan_id)
        installments = self.repo.get_installments(plan.id)
        total = len(installments)
        remaining = max(0, total - subscription.installments_paid)
        next_amount = (
            installments[subscription.current_installment - 1].amount
            if remaining and subscription.current_installment <= total
            else Decimal("0")
        )
        return SubscriptionMeSchema(
            subscription_id=subscription.id,
            plan_name=plan.name,
            status=subscription.subscription_status,
            total_duration_days=plan.duration_days,
            installments_paid=subscription.installments_paid,
            installments_remaining=remaining,
            next_payment_amount=next_amount,
            currency=plan.currency,
            network=plan.network,
            start_date=subscription.start_date,
            end_date=subscription.end_date,
        )

    def change_plan(
        self, user: UserContext, subscription_id: str, payload: ChangePlanRequest
    ) -> SubscriptionSchema:
        subscription = self._owned_subscription(user, subscription_id)
        plan = self._get_plan_or_404(payload.plan_id)
        if not plan.is_active:
            raise ValidationError("Subscription plan is not active.")
        subscription.plan_id = plan.id
        self.repo.save(subscription)
        return SubscriptionSchema(
            subscription_id=subscription.id,
            plan_id=subscription.plan_id,
            status=subscription.subscription_status,
        )

    def cancel_subscription(
        self, user: UserContext, subscription_id: str
    ) -> SubscriptionStatusSchema:
        subscription = self._owned_subscription(user, subscription_id)
        subscription.subscription_status = "CANCELLED"
        self.repo.save(subscription)
        return SubscriptionStatusSchema(
            subscription_id=subscription.id, status=subscription.subscription_status
        )

    def subscription_history(
        self, user: UserContext, status: str | None, offset: int, limit: int
    ) -> tuple[list[SubscriptionHistorySchema], int]:
        rows, total = self.repo.list_subscriptions(user.user_id, status, offset, limit)
        items = [
            SubscriptionHistorySchema(
                subscription_id=row.id,
                plan_id=row.plan_id,
                status=row.subscription_status,
                start_date=row.start_date,
                end_date=row.end_date,
                created_at=row.created_at,
            )
            for row in rows
        ]
        return items, total

    def generate_payment(
        self, user: UserContext, payload: PaymentInstructionRequest
    ) -> PaymentSchema:
        subscription = self._owned_subscription(user, payload.subscription_id)
        if subscription.subscription_status in ("CANCELLED", "EXPIRED"):
            raise ConflictError("Subscription is not payable.")
        installment = self.repo.get_installment(subscription.plan_id, payload.installment_number)
        if installment is None:
            raise ResourceResourceNotFoundError("Installment not found.")
        if payload.installment_number <= subscription.installments_paid:
            raise ConflictError("Installment has already been paid.")
        existing = self.repo.get_pending_payment(subscription.id, installment.id)
        if existing:
            return self._payment_schema(existing)

        settings = get_settings()
        payment = self.repo.save(
            SubscriptionPayment(
                subscription_id=subscription.id,
                installment_id=installment.id,
                user_id=subscription.user_id,
                amount=installment.amount,
                currency="USDT",
                network="BSC",
                token_contract=settings.bsc_usdt_contract,
                receiving_address=settings.bsc_receiving_address,
                payment_status="PENDING",
            )
        )
        return self._payment_schema(payment)

    def verify_payment(
        self, user: UserContext, payment_id: str, payload: PaymentVerifyRequest
    ) -> PaymentVerifiedSchema:
        payment = self.repo.get_payment(payment_id)
        if payment is None:
            raise ResourceResourceNotFoundError("Payment not found.")
        require_own_or_admin(user, payment.user_id)
        if payment.payment_status == "CONFIRMED":
            raise ConflictError("Payment has already been confirmed.")
        duplicate = self.repo.get_payment_by_hash(payload.transaction_hash)
        if duplicate and duplicate.id != payment.id:
            raise ConflictError("Transaction hash has already been used.")

        try:
            result = BscUsdtVerifier().verify_transaction(
                payload.transaction_hash, float(payment.amount)
            )
        except PaymentVerificationError as exc:
            raise ValidationError(str(exc)) from exc

        now = datetime.now(UTC)
        payment.transaction_hash = payload.transaction_hash
        payment.payment_status = "CONFIRMED"
        payment.block_number = int(result["block_number"])
        payment.confirmed_at = now
        self.repo.save(payment)

        subscription = self.repo.get_subscription(payment.subscription_id)
        installment = self.repo.get_installment_by_id(payment.installment_id)
        if subscription and installment:
            installments = self.repo.get_installments(subscription.plan_id)
            if subscription.subscription_status != "CANCELLED":
                subscription.subscription_status = "ACTIVE"
            subscription.installments_paid += 1
            installment_count = len(installments) or subscription.current_installment
            subscription.current_installment = min(
                subscription.installments_paid + 1, installment_count
            )
            paid_installments = installments[: subscription.installments_paid]
            paid_days = sum(item.duration_days for item in paid_installments)
            subscription.end_date = (subscription.start_date or now) + timedelta(days=paid_days)
            self.repo.save(subscription)

            invoice = self.repo.get_invoice_for_installment(
                subscription.id, installment.installment_number
            )
            if invoice:
                invoice.invoice_status = "PAID"
                invoice.paid_at = now
                self.repo.save(invoice)

        return PaymentVerifiedSchema(
            payment_id=payment.id,
            transaction_hash=payment.transaction_hash,
            amount=payment.amount,
            currency=payment.currency,
            network=payment.network,
            status=payment.payment_status,
        )

    def payment_history(
        self,
        user: UserContext,
        status: str | None,
        subscription_id: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[PaymentListItem], int]:
        scope_user_id = None if user.role == "ADMIN" else user.user_id
        rows, total = self.repo.list_payments(
            scope_user_id, subscription_id, status, start_date, end_date, offset, limit
        )
        items = [
            PaymentListItem(
                payment_id=row.id,
                subscription_id=row.subscription_id,
                installment_id=row.installment_id,
                amount=row.amount,
                currency=row.currency,
                network=row.network,
                transaction_hash=row.transaction_hash,
                status=row.payment_status,
                created_at=row.created_at,
            )
            for row in rows
        ]
        return items, total

    def get_payment(self, user: UserContext, payment_id: str) -> PaymentListItem:
        payment = self.repo.get_payment(payment_id)
        if payment is None:
            raise ResourceResourceNotFoundError("Payment not found.")
        require_own_or_admin(user, payment.user_id)
        return PaymentListItem(
            payment_id=payment.id,
            subscription_id=payment.subscription_id,
            installment_id=payment.installment_id,
            amount=payment.amount,
            currency=payment.currency,
            network=payment.network,
            transaction_hash=payment.transaction_hash,
            status=payment.payment_status,
            created_at=payment.created_at,
        )

    def refund_payment(self, payment_id: str, reason: str) -> RefundResponse:
        payment = self.repo.get_payment(payment_id)
        if payment is None:
            raise ResourceResourceNotFoundError("Payment not found.")
        if not reason:
            raise ValidationError("A refund reason is required.")
        payment.payment_status = "REFUNDED"
        self.repo.save(payment)
        return RefundResponse(payment_id=payment.id, status=payment.payment_status)

    def list_invoices(
        self,
        user: UserContext,
        status: str | None,
        subscription_id: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[InvoiceSchema], int]:
        scope_user_id = None if user.role == "ADMIN" else user.user_id
        rows, total = self.repo.list_invoices(scope_user_id, subscription_id, status, offset, limit)
        return [self._invoice_schema(row) for row in rows], total

    def get_invoice(self, user: UserContext, invoice_id: str) -> InvoiceSchema:
        invoice = self.repo.get_invoice(invoice_id)
        if invoice is None:
            raise ResourceResourceNotFoundError("Invoice not found.")
        require_own_or_admin(user, invoice.user_id)
        return self._invoice_schema(invoice)

    def upcoming_invoices(self, user_id: str) -> list[InvoiceSchema]:
        now = datetime.now(UTC)
        return [
            self._invoice_schema(invoice)
            for invoice in self.repo.list_upcoming_invoices(user_id, now)
        ]

    def overdue_invoices(self, offset: int, limit: int) -> tuple[list[InvoiceSchema], int]:
        now = datetime.now(UTC)
        rows, total = self.repo.list_overdue_invoices(now, offset, limit)
        items = []
        for invoice in rows:
            invoice.invoice_status = "OVERDUE"
            items.append(self._invoice_schema(self.repo.save(invoice)))
        return items, total

    def _owned_subscription(self, user: UserContext, subscription_id: str) -> UserSubscription:
        subscription = self.repo.get_subscription(subscription_id)
        if subscription is None:
            raise ResourceResourceNotFoundError("Subscription not found.")
        require_own_or_admin(user, subscription.user_id)
        return subscription

    def _get_plan_or_404(self, plan_id: str) -> SubscriptionPlan:
        plan = self.repo.get_plan(plan_id)
        if plan is None:
            raise ResourceResourceNotFoundError("Subscription plan not found.")
        return plan

    def _plan_schema(self, plan: SubscriptionPlan) -> PlanSchema:
        installments = self.repo.get_installments(plan.id)
        return PlanSchema(
            plan_id=plan.id,
            name=plan.name,
            price=plan.monthly_price,
            currency=plan.currency,
            duration_days=plan.duration_days,
            installments=[
                InstallmentSchema(
                    part=item.installment_number,
                    duration_days=item.duration_days,
                    amount=item.amount,
                )
                for item in installments
            ],
            network=plan.network,
            status="ACTIVE" if plan.is_active else "INACTIVE",
        )

    @staticmethod
    def _payment_schema(payment: SubscriptionPayment) -> PaymentSchema:
        return PaymentSchema(
            payment_id=payment.id,
            amount=payment.amount,
            currency=payment.currency,
            network=payment.network,
            token_contract=payment.token_contract,
            receiving_address=payment.receiving_address,
            status=payment.payment_status,
        )

    @staticmethod
    def _invoice_schema(invoice: SubscriptionInvoice) -> InvoiceSchema:
        return InvoiceSchema(
            invoice_id=invoice.id,
            subscription_id=invoice.subscription_id,
            installment_number=invoice.installment_number,
            amount=invoice.amount,
            currency=invoice.currency,
            status=invoice.invoice_status,
            due_date=invoice.due_date,
            paid_at=invoice.paid_at,
        )
