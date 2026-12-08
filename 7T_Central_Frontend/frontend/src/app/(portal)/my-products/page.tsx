"use client";

import { useState } from "react";
import { CheckCircle2, CreditCard } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { useProducts } from "@/features/catalog/hooks";
import type { Product, ProductPlan } from "@/features/catalog/api";
import {
  useInitiatePayment,
  useSubscriptions,
  useVerifyPayment,
} from "@/features/subscriptions/hooks";
import { titleCase } from "@/lib/format";

interface CheckoutState {
  product: Product;
  plan: ProductPlan;
  installment: number;
  paymentId: string | null;
  instructions: Record<string, string | null> | null;
}

export default function MyProductsPage() {
  const products = useProducts();
  const subscriptions = useSubscriptions();
  const initiate = useInitiatePayment();
  const verify = useVerifyPayment();
  const [checkout, setCheckout] = useState<CheckoutState | null>(null);
  const [txHash, setTxHash] = useState("");
  const [error, setError] = useState<string | null>(null);

  const activeByProduct = new Map(
    (subscriptions.data ?? []).filter((s) => s.status === "ACTIVE").map((s) => [s.product_id, s]),
  );

  async function startCheckout(product: Product, plan: ProductPlan, installment: number) {
    setError(null);
    setTxHash("");
    setCheckout({ product, plan, installment, paymentId: null, instructions: null });
    try {
      const result = await initiate.mutateAsync({
        product_id: product.id,
        plan_id: plan.plan_id,
        installment_number: installment,
      });
      setCheckout((current) =>
        current
          ? {
              ...current,
              paymentId: result.data.payment.id,
              instructions: result.data.instructions as unknown as Record<string, string | null>,
            }
          : current,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start checkout.");
    }
  }

  async function submitVerification() {
    if (!checkout?.paymentId) return;
    setError(null);
    if (!/^0x[0-9a-fA-F]{64}$/.test(txHash.trim())) {
      setError("Enter a valid BSC transaction hash (0x followed by 64 hex characters).");
      return;
    }
    try {
      await verify.mutateAsync({ id: checkout.paymentId, txHash: txHash.trim() });
      setCheckout(null);
      setTxHash("");
      await subscriptions.refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    }
  }

  return (
    <>
      <PageHeader title="My Products" description="Subscribe to a product plan. Access activates after on-chain verification." />

      {error ? (
        <div className="mb-4 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">{error}</div>
      ) : null}

      {products.isLoading ? <LoadingState label="Loading products…" /> : null}
      {products.isError ? <ErrorState error={products.error} onRetry={() => products.refetch()} /> : null}
      {products.data && products.data.length === 0 ? (
        <EmptyState title="No products yet" description="New 7T products will appear here as they launch." />
      ) : null}

      <div className="grid gap-4">
        {(products.data ?? []).map((product) => {
          const active = activeByProduct.get(product.id);
          return (
            <Card key={product.id} className="border-border/80 bg-card/60">
              <CardHeader className="flex flex-row items-start justify-between gap-3">
                <div>
                  <CardTitle className="text-base">{product.name}</CardTitle>
                  <p className="mt-1 text-sm text-muted-foreground">{product.description ?? product.slug}</p>
                </div>
                {active ? <Badge variant="success">Active</Badge> : <Badge variant="neutral">Not subscribed</Badge>}
              </CardHeader>
              <CardContent className="space-y-3">
                {(product.plans ?? []).map((plan) => {
                  const installments = plan.installments?.length ? plan.installments : [{ installment_number: 1, amount: plan.monthly_price, duration_days: plan.duration_days }];
                  const selected = checkout?.product.id === product.id && checkout?.plan.plan_id === plan.plan_id;
                  return (
                    <div key={plan.plan_id} className="rounded-lg border border-border bg-background/60 p-4">
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                        <div>
                          <p className="font-medium">{plan.name}</p>
                          <p className="text-sm text-muted-foreground">
                            {plan.currency} {plan.monthly_price} / {plan.duration_days} days
                          </p>
                        </div>
                        {active ? (
                          <span className="flex items-center gap-1 text-sm text-emerald-400">
                            <CheckCircle2 className="h-4 w-4" /> Subscribed
                          </span>
                        ) : (
                          <div className="flex items-center gap-2">
                            {installments.length > 1 ? (
                              <Select
                                aria-label="Installment option"
                                className="w-40"
                                value={selected ? checkout?.installment : 1}
                                onChange={(event) => void startCheckout(product, plan, Number(event.target.value))}
                              >
                                {installments.map((installment) => (
                                  <option key={installment.installment_number} value={installment.installment_number}>
                                    {installment.installment_number === 1
                                      ? "Pay in full"
                                      : `${installment.installment_number} × ${plan.currency} ${installment.amount}`}
                                  </option>
                                ))}
                              </Select>
                            ) : null}
                            <Button size="sm" onClick={() => void startCheckout(product, plan, installments[0]?.installment_number ?? 1)}>
                              <CreditCard className="h-4 w-4" /> Subscribe
                            </Button>
                          </div>
                        )}
                      </div>

                      {selected && !active ? (
                        <div className="mt-4 rounded-md border border-primary/30 bg-primary/5 p-4">
                          {initiate.isPending && !checkout?.instructions ? (
                            <p className="text-sm text-muted-foreground">Preparing payment instructions…</p>
                          ) : null}
                          {checkout?.instructions ? (
                            <div className="space-y-3 text-sm">
                              <p className="font-medium">Send payment to activate</p>
                              <dl className="grid gap-2 sm:grid-cols-2">
                                <div>
                                  <dt className="text-muted-foreground">Amount</dt>
                                  <dd>
                                    {checkout.instructions.currency} {checkout.instructions.amount}
                                  </dd>
                                </div>
                                <div>
                                  <dt className="text-muted-foreground">Network</dt>
                                  <dd>BNB Smart Chain (BSC)</dd>
                                </div>
                                <div className="sm:col-span-2">
                                  <dt className="text-muted-foreground">Send to address</dt>
                                  <dd className="break-all font-mono text-xs">{checkout.instructions.to_address ?? "Configured by provider"}</dd>
                                </div>
                                {checkout.instructions.token_contract ? (
                                  <div className="sm:col-span-2">
                                    <dt className="text-muted-foreground">Token contract</dt>
                                    <dd className="break-all font-mono text-xs">{checkout.instructions.token_contract}</dd>
                                  </div>
                                ) : null}
                              </dl>
                              <div className="space-y-1.5">
                                <label htmlFor={`tx-${plan.plan_id}`} className="text-sm font-medium">
                                  Transaction hash
                                </label>
                                <Input
                                  id={`tx-${plan.plan_id}`}
                                  placeholder="0x…"
                                  value={txHash}
                                  onChange={(event) => setTxHash(event.target.value)}
                                />
                              </div>
                              <div className="flex flex-wrap gap-2">
                                <Button size="sm" onClick={() => void submitVerification()} disabled={verify.isPending}>
                                  {verify.isPending ? "Verifying…" : "Verify payment"}
                                </Button>
                                <Button size="sm" variant="ghost" onClick={() => setCheckout(null)}>
                                  Cancel
                                </Button>
                              </div>
                              <p className="text-xs text-muted-foreground">
                                Done {titleCase(checkout.instructions.provider ?? "provider")} · Access is granted only after the server verifies the transaction.
                              </p>
                            </div>
                          ) : null}
                        </div>
                      ) : null}
                    </div>
                  );
                })}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </>
  );
}
