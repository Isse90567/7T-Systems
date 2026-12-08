from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.features.subscriptions.models import (
    SubscriptionInstallment,
    SubscriptionInvoice,
    SubscriptionPayment,
    SubscriptionPlan,
    UserSubscription,
)


class SubscriptionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, entity: Any) -> Any:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def list_plans(self, active_only: bool = False) -> list[SubscriptionPlan]:
        query = select(SubscriptionPlan)
        if active_only:
            query = query.where(SubscriptionPlan.is_active.is_(True))
        return list(self.db.scalars(query.order_by(SubscriptionPlan.created_at)).all())

    def get_plan(self, plan_id: str) -> SubscriptionPlan | None:
        return self.db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.id == plan_id))

    def get_installments(self, plan_id: str) -> list[SubscriptionInstallment]:
        return list(
            self.db.scalars(
                select(SubscriptionInstallment)
                .where(SubscriptionInstallment.plan_id == plan_id)
                .order_by(SubscriptionInstallment.installment_number)
            ).all()
        )

    def get_installment(self, plan_id: str, number: int) -> SubscriptionInstallment | None:
        return self.db.scalar(
            select(SubscriptionInstallment).where(
                SubscriptionInstallment.plan_id == plan_id,
                SubscriptionInstallment.installment_number == number,
            )
        )

    def get_installment_by_id(self, installment_id: str) -> SubscriptionInstallment | None:
        return self.db.scalar(
            select(SubscriptionInstallment).where(SubscriptionInstallment.id == installment_id)
        )

    def get_active_subscription(self, user_id: str) -> UserSubscription | None:
        return self.db.scalar(
            select(UserSubscription).where(
                UserSubscription.user_id == user_id,
                UserSubscription.subscription_status == "ACTIVE",
            )
        )

    def get_latest_subscription(self, user_id: str) -> UserSubscription | None:
        return self.db.scalar(
            select(UserSubscription)
            .where(UserSubscription.user_id == user_id)
            .order_by(UserSubscription.created_at.desc())
        )

    def get_subscription(self, subscription_id: str) -> UserSubscription | None:
        return self.db.scalar(
            select(UserSubscription).where(UserSubscription.id == subscription_id)
        )

    def list_subscriptions(
        self, user_id: str, status: str | None, offset: int, limit: int
    ) -> tuple[list[UserSubscription], int]:
        conditions = [UserSubscription.user_id == user_id]
        if status:
            conditions.append(UserSubscription.subscription_status == status)
        total = (
            self.db.scalar(select(func.count()).select_from(UserSubscription).where(*conditions))
            or 0
        )
        rows = self.db.scalars(
            select(UserSubscription)
            .where(*conditions)
            .order_by(UserSubscription.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(rows), total

    def get_payment(self, payment_id: str) -> SubscriptionPayment | None:
        return self.db.scalar(
            select(SubscriptionPayment).where(SubscriptionPayment.id == payment_id)
        )

    def get_payment_by_hash(self, transaction_hash: str) -> SubscriptionPayment | None:
        return self.db.scalar(
            select(SubscriptionPayment).where(
                SubscriptionPayment.transaction_hash == transaction_hash
            )
        )

    def get_pending_payment(
        self, subscription_id: str, installment_id: str
    ) -> SubscriptionPayment | None:
        return self.db.scalar(
            select(SubscriptionPayment).where(
                SubscriptionPayment.subscription_id == subscription_id,
                SubscriptionPayment.installment_id == installment_id,
                SubscriptionPayment.payment_status.in_(["PENDING", "PENDING_VERIFICATION"]),
            )
        )

    def list_payments(
        self,
        user_id: str | None,
        subscription_id: str | None,
        status: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[SubscriptionPayment], int]:
        conditions = []
        if user_id:
            conditions.append(SubscriptionPayment.user_id == user_id)
        if subscription_id:
            conditions.append(SubscriptionPayment.subscription_id == subscription_id)
        if status:
            conditions.append(SubscriptionPayment.payment_status == status)
        if start_date:
            conditions.append(SubscriptionPayment.created_at >= start_date)
        if end_date:
            conditions.append(SubscriptionPayment.created_at <= end_date)
        total = (
            self.db.scalar(select(func.count()).select_from(SubscriptionPayment).where(*conditions))
            or 0
        )
        rows = self.db.scalars(
            select(SubscriptionPayment)
            .where(*conditions)
            .order_by(SubscriptionPayment.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(rows), total

    def get_invoice_for_installment(
        self, subscription_id: str, installment_number: int
    ) -> SubscriptionInvoice | None:
        return self.db.scalar(
            select(SubscriptionInvoice).where(
                SubscriptionInvoice.subscription_id == subscription_id,
                SubscriptionInvoice.installment_number == installment_number,
            )
        )

    def get_invoice(self, invoice_id: str) -> SubscriptionInvoice | None:
        return self.db.scalar(
            select(SubscriptionInvoice).where(SubscriptionInvoice.id == invoice_id)
        )

    def list_invoices(
        self,
        user_id: str | None,
        subscription_id: str | None,
        status: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[SubscriptionInvoice], int]:
        conditions = []
        if user_id:
            conditions.append(SubscriptionInvoice.user_id == user_id)
        if subscription_id:
            conditions.append(SubscriptionInvoice.subscription_id == subscription_id)
        if status:
            conditions.append(SubscriptionInvoice.invoice_status == status)
        total = (
            self.db.scalar(select(func.count()).select_from(SubscriptionInvoice).where(*conditions))
            or 0
        )
        rows = self.db.scalars(
            select(SubscriptionInvoice)
            .where(*conditions)
            .order_by(SubscriptionInvoice.due_date)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(rows), total

    def list_upcoming_invoices(self, user_id: str, now: datetime) -> list[SubscriptionInvoice]:
        return list(
            self.db.scalars(
                select(SubscriptionInvoice)
                .where(
                    SubscriptionInvoice.user_id == user_id,
                    SubscriptionInvoice.invoice_status == "PENDING",
                    SubscriptionInvoice.due_date >= now,
                )
                .order_by(SubscriptionInvoice.due_date)
            ).all()
        )

    def list_overdue_invoices(
        self, now: datetime, offset: int, limit: int
    ) -> tuple[list[SubscriptionInvoice], int]:
        conditions = [
            SubscriptionInvoice.invoice_status == "PENDING",
            SubscriptionInvoice.due_date < now,
        ]
        total = (
            self.db.scalar(select(func.count()).select_from(SubscriptionInvoice).where(*conditions))
            or 0
        )
        rows = self.db.scalars(
            select(SubscriptionInvoice)
            .where(*conditions)
            .order_by(SubscriptionInvoice.due_date)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(rows), total
