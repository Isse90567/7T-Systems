"use client";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeader } from "@/components/page-header";
import { useInvoices, useMySubscription, useOverdueInvoices, usePayments, usePlans, useSubscriptionHistory, useUpcomingPayments } from "@/features/subscriptions/hooks";
import { BillingTables } from "@/features/subscriptions/components/billing-tables";
import { PaymentForms } from "@/features/subscriptions/components/payment-forms";
import { PlanCard } from "@/features/subscriptions/components/plan-card";
import { SubscriptionStatusCard } from "@/features/subscriptions/components/subscription-status-card";
import { subscriptionId } from "@/features/subscriptions/types";

export default function SubscriptionsPage() {
  const plansQuery = usePlans();
  const subscriptionQuery = useMySubscription();
  const historyQuery = useSubscriptionHistory(1);
  const paymentsQuery = usePayments(1);
  const invoicesQuery = useInvoices(1);
  const upcomingQuery = useUpcomingPayments();
  const overdueQuery = useOverdueInvoices();
  const subscription = subscriptionQuery.data;

  return (
    <>
      <PageHeader title="Subscriptions" description="Plans, installment payments and billing history." />

      <SubscriptionStatusCard subscription={subscription ?? null} />

      <h2 className="mb-3 text-base font-semibold">Available plans</h2>
      {plansQuery.isPending ? (
        <LoadingState label="Loading plans…" rows={3} />
      ) : plansQuery.isError ? (
        <ErrorState error={plansQuery.error} onRetry={() => void plansQuery.refetch()} />
      ) : (plansQuery.data ?? []).length === 0 ? (
        <EmptyState title="No plans available" description="Plans will appear here once published." />
      ) : (
        <div className="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {(plansQuery.data ?? []).map((plan) => (
            <PlanCard key={plan.plan_id ?? plan.id} plan={plan} />
          ))}
        </div>
      )}

      <PaymentForms subscriptionId={subscription ? subscriptionId(subscription) : undefined} />

      <h2 className="mb-3 text-base font-semibold">Billing</h2>
      {paymentsQuery.isPending || invoicesQuery.isPending || historyQuery.isPending ? (
        <LoadingState label="Loading billing records…" rows={5} />
      ) : paymentsQuery.isError || invoicesQuery.isError || historyQuery.isError ? (
        <ErrorState
          error={paymentsQuery.error ?? invoicesQuery.error ?? historyQuery.error}
          onRetry={() => {
            void paymentsQuery.refetch();
            void invoicesQuery.refetch();
            void historyQuery.refetch();
          }}
        />
      ) : (
        <BillingTables
          payments={paymentsQuery.data?.data ?? []}
          invoices={invoicesQuery.data?.data ?? []}
          history={historyQuery.data?.data ?? []}
          upcoming={upcomingQuery.data ?? []}
          overdue={overdueQuery.data ?? []}
        />
      )}
    </>
  );
}
