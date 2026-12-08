"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { MarketingSection } from "@/components/marketing";
import { ErrorState, LoadingState } from "@/components/data-state";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useProductBySlug } from "@/features/catalog/hooks";
import { useAuthStore } from "@/stores/auth-store";

export default function ProductDetailPage() {
  const params = useParams<{ slug: string }>();
  const product = useProductBySlug(params?.slug);
  const session = useAuthStore((state) => state.session);

  return (
    <MarketingSection
      eyebrow="Product"
      title={product.data?.name ?? "Product"}
      description={product.data?.description ?? "Product details and available plans."}
    >
      <div className="mt-10 space-y-6">
        {product.isLoading ? <LoadingState label="Loading product…" /> : null}
        {product.isError ? <ErrorState error={product.error} onRetry={() => product.refetch()} /> : null}
        {product.data ? (
          <>
            <div className="flex flex-wrap items-center gap-3">
              <Badge variant={product.data.status === "ACTIVE" ? "success" : "neutral"}>{product.data.status}</Badge>
              <span className="text-sm text-muted-foreground">{product.data.slug}</span>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {(product.data.plans ?? []).map((plan) => (
                <Card key={plan.plan_id} className="border-border/80 bg-card/60">
                  <CardHeader>
                    <CardTitle className="text-base">{plan.name}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    <p className="text-2xl font-semibold">
                      {plan.currency} {plan.monthly_price}
                      <span className="ml-1 text-sm font-normal text-muted-foreground">/ period</span>
                    </p>
                    <p className="text-muted-foreground">{plan.duration_days} day billing period</p>
                    {plan.installments && plan.installments.length > 0 ? (
                      <div>
                        <p className="font-medium">Installments</p>
                        <ul className="mt-1 space-y-1 text-muted-foreground">
                          {plan.installments.map((installment) => (
                            <li key={installment.installment_number} className="flex items-center gap-2">
                              <CheckCircle2 className="h-3.5 w-3.5 text-accent" />
                              {installment.installment_number === 1
                                ? "Pay in full"
                                : `${installment.installment_number} payments of ${plan.currency} ${installment.amount}`}
                            </li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </CardContent>
                </Card>
              ))}
            </div>
            <div>
              <Link
                href={session ? "/my-products" : "/login?next=%2Fmy-products"}
                className={buttonVariants({ size: "lg" })}
              >
                {session ? "Manage in portal" : "Sign in to subscribe"} <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </>
        ) : null}
      </div>
    </MarketingSection>
  );
}
