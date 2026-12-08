"use client";

import { useState } from "react";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate, formatNumber } from "@/lib/format";
import { useCancelSubscription } from "../hooks";
import { subscriptionId, subscriptionStatus, type Subscription } from "../types";

export function SubscriptionStatusCard({ subscription }: { subscription: Subscription | null }) {
  const [confirmCancel, setConfirmCancel] = useState(false);
  const id = subscription ? subscriptionId(subscription) : "";
  const cancel = useCancelSubscription(id);
  const paid = subscription?.installments_paid ?? 0;
  const remaining = subscription?.installments_remaining ?? 0;
  const progress = paid + remaining > 0 ? Math.round((paid / (paid + remaining)) * 100) : 0;

  return (
    <>
      <Card className="mb-6">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Current subscription</CardTitle>
          {subscription ? <StatusBadge value={subscriptionStatus(subscription)} /> : null}
        </CardHeader>
        <CardContent>
          {!subscription ? (
            <p className="text-sm text-muted-foreground">You do not have a subscription yet. Choose a plan below.</p>
          ) : (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Plan</p>
                  <p className="mt-1 font-medium">{subscription.plan_name ?? "—"}</p>
                </div>
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Period</p>
                  <p className="mt-1 text-sm">
                    {formatDate(subscription.start_date)} → {formatDate(subscription.end_date)}
                  </p>
                </div>
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Next payment</p>
                  <p className="mt-1 text-sm">
                    {formatNumber(subscription.next_payment_amount)} {subscription.currency ?? "USDT"}
                  </p>
                </div>
                <div>
                  <p className="text-xs uppercase text-muted-foreground">Network</p>
                  <p className="mt-1 text-sm">{subscription.network ?? "BSC"}</p>
                </div>
              </div>
              <div className="mt-5">
                <div className="mb-2 flex justify-between text-sm text-muted-foreground">
                  <span>
                    Installments paid: {paid} / {paid + remaining}
                  </span>
                  <span>{progress}%</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                  <div className="h-full rounded-full bg-primary" style={{ width: `${progress}%` }} />
                </div>
              </div>
              {subscriptionStatus(subscription) !== "CANCELLED" && id ? (
                <Button variant="outline" size="sm" className="mt-5" onClick={() => setConfirmCancel(true)} disabled={cancel.isPending}>
                  Cancel subscription
                </Button>
              ) : null}
              {cancel.isError ? (
                <p className="mt-3 text-sm text-destructive">
                  {cancel.error instanceof Error ? cancel.error.message : "Could not cancel subscription."}
                </p>
              ) : null}
            </>
          )}
        </CardContent>
      </Card>
      <ConfirmDialog
        open={confirmCancel}
        title="Cancel subscription?"
        description="Your subscription will be cancelled and trading access may be paused."
        confirmLabel="Cancel subscription"
        loading={cancel.isPending}
        onCancel={() => setConfirmCancel(false)}
        onConfirm={() => cancel.mutate(undefined, { onSuccess: () => setConfirmCancel(false) })}
      />
    </>
  );
}
