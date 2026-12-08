import type { ReactNode } from "react";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import type { Invoice, Payment, Subscription, UpcomingPayment } from "../types";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

function Empty({ label }: { label: string }) {
  return <p className="py-4 text-center text-sm text-muted-foreground">{label}</p>;
}

export function BillingTables({
  payments,
  invoices,
  history,
  upcoming,
  overdue,
}: {
  payments: Payment[];
  invoices: Invoice[];
  history: Subscription[];
  upcoming: UpcomingPayment[];
  overdue: Invoice[];
}) {
  return (
    <div className="grid gap-4">
      <Section title="Payment history">
        {payments.length === 0 ? (
          <Empty label="No payments recorded yet." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Created</TableHead>
                <TableHead>Installment</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Network</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Transaction</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {payments.map((payment) => (
                <TableRow key={payment.payment_id ?? payment.id}>
                  <TableCell className="whitespace-nowrap text-muted-foreground">{formatDate(payment.created_at)}</TableCell>
                  <TableCell>{payment.installment_number ?? "—"}</TableCell>
                  <TableCell>
                    {formatNumber(payment.amount)} {payment.currency ?? "USDT"}
                  </TableCell>
                  <TableCell>{payment.network ?? "BSC"}</TableCell>
                  <TableCell>
                    <StatusBadge value={payment.status ?? payment.payment_status} />
                  </TableCell>
                  <TableCell className="max-w-[220px] truncate font-mono text-xs">{payment.transaction_hash ?? "—"}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Section>

      <Section title="Invoices">
        {invoices.length === 0 ? (
          <Empty label="No invoices yet." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Invoice</TableHead>
                <TableHead>Installment</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Due</TableHead>
                <TableHead>Paid</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {invoices.map((invoice) => (
                <TableRow key={invoice.invoice_id ?? invoice.id}>
                  <TableCell className="font-mono text-xs">{invoice.invoice_id ?? invoice.id}</TableCell>
                  <TableCell>{invoice.installment_number ?? "—"}</TableCell>
                  <TableCell>
                    {formatNumber(invoice.amount)} {invoice.currency ?? "USDT"}
                  </TableCell>
                  <TableCell>{formatDate(invoice.due_date)}</TableCell>
                  <TableCell>{formatDate(invoice.paid_at)}</TableCell>
                  <TableCell>
                    <StatusBadge value={invoice.invoice_status ?? invoice.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Section>

      <Section title="Upcoming and overdue">
        {upcoming.length === 0 && overdue.length === 0 ? (
          <Empty label="No upcoming or overdue installments." />
        ) : (
          <div className="space-y-2">
            {upcoming.map((item, index) => (
              <div key={index} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border p-3 text-sm">
                <span>Installment {item.installment_number ?? "—"} · {formatNumber(typeof item.amount === "number" ? item.amount : null)} {String(item.currency ?? "USDT")}</span>
                <span className="text-muted-foreground">Due {formatDate(typeof item.due_date === "string" ? item.due_date : null)}</span>
              </div>
            ))}
            {overdue.map((invoice) => (
              <div key={invoice.invoice_id ?? invoice.id} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-red-500/30 bg-red-500/5 p-3 text-sm">
                <span>
                  Overdue installment {invoice.installment_number ?? "—"} · {formatNumber(invoice.amount)}{" "}
                  {invoice.currency ?? "USDT"}
                </span>
                <StatusBadge value="OVERDUE" />
              </div>
            ))}
          </div>
        )}
      </Section>

      <Section title="Subscription history">
        {history.length === 0 ? (
          <Empty label="No previous subscriptions." />
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Plan</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Start</TableHead>
                <TableHead>End</TableHead>
                <TableHead>Installments paid</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {history.map((item) => (
                <TableRow key={item.subscription_id ?? item.id}>
                  <TableCell className="font-medium">{item.plan_name ?? "—"}</TableCell>
                  <TableCell>
                    <StatusBadge value={item.status ?? item.subscription_status} />
                  </TableCell>
                  <TableCell className="text-muted-foreground">{formatDate(item.start_date)}</TableCell>
                  <TableCell className="text-muted-foreground">{formatDate(item.end_date)}</TableCell>
                  <TableCell>{item.installments_paid ?? 0}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Section>
    </div>
  );
}
