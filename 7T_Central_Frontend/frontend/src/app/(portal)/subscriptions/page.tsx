"use client";

import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { usePayments, useSubscriptions } from "@/features/subscriptions/hooks";
import { formatDate } from "@/lib/format";

function statusVariant(status: string) {
  switch (status) {
    case "ACTIVE":
    case "CONFIRMED":
      return "success" as const;
    case "PENDING":
    case "PROCESSING":
      return "warning" as const;
    case "FAILED":
    case "CANCELLED":
      return "danger" as const;
    default:
      return "neutral" as const;
  }
}

export default function SubscriptionsPage() {
  const subscriptions = useSubscriptions();
  const payments = usePayments();

  return (
    <>
      <PageHeader title="Subscriptions" description="Your product subscriptions and payment history." />

      <section className="mb-8">
        <h2 className="mb-3 text-sm font-semibold text-muted-foreground">Subscriptions</h2>
        {subscriptions.isLoading ? <LoadingState rows={2} /> : null}
        {subscriptions.isError ? <ErrorState error={subscriptions.error} onRetry={() => subscriptions.refetch()} /> : null}
        {subscriptions.data && subscriptions.data.length === 0 ? (
          <EmptyState title="No subscriptions" description="Subscribe to a product from My Products to see it here." />
        ) : null}
        <div className="grid gap-4">
          {(subscriptions.data ?? []).map((sub) => (
            <Card key={sub.id} className="border-border/80 bg-card/60">
              <CardHeader className="flex flex-row items-start justify-between gap-3">
                <div>
                  <CardTitle className="text-base">{sub.plan_snapshot?.name ?? sub.plan_id}</CardTitle>
                  <p className="mt-1 text-xs text-muted-foreground">ID {sub.id}</p>
                </div>
                <Badge variant={statusVariant(sub.status)}>{sub.status}</Badge>
              </CardHeader>
              <CardContent className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <p className="text-muted-foreground">Billing</p>
                  <p>{sub.plan_snapshot?.currency} {sub.plan_snapshot?.monthly_price} / {sub.plan_snapshot?.duration_days ?? "—"} days</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Installments</p>
                  <p>{sub.installments_paid} paid · current #{sub.current_installment}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Started</p>
                  <p>{formatDate(sub.start_date)}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Ends</p>
                  <p>{formatDate(sub.end_date)}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-sm font-semibold text-muted-foreground">Payment history</h2>
        {payments.isLoading ? <LoadingState rows={3} /> : null}
        {payments.isError ? <ErrorState error={payments.error} onRetry={() => payments.refetch()} /> : null}
        {payments.data && payments.data.length === 0 ? (
          <EmptyState title="No payments yet" description="Completed and pending payments will be listed here." />
        ) : null}
        {payments.data && payments.data.length > 0 ? (
          <Card className="border-border/80 bg-card/60">
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Date</TableHead>
                    <TableHead>Kind</TableHead>
                    <TableHead>Amount</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Reference</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {payments.data.map((payment) => (
                    <TableRow key={payment.id}>
                      <TableCell className="whitespace-nowrap">{formatDate(payment.created_at)}</TableCell>
                      <TableCell>{payment.kind}</TableCell>
                      <TableCell className="whitespace-nowrap">
                        {payment.currency} {payment.amount}
                      </TableCell>
                      <TableCell>
                        <Badge variant={statusVariant(payment.status)}>{payment.status}</Badge>
                      </TableCell>
                      <TableCell className="max-w-[16rem] truncate font-mono text-xs text-muted-foreground">
                        {payment.provider_ref ?? payment.id}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        ) : null}
      </section>
    </>
  );
}
