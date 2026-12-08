"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { MarketingSection } from "@/components/marketing";
import { ErrorState, EmptyState, LoadingState } from "@/components/data-state";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useProducts } from "@/features/catalog/hooks";

export default function ProductsPage() {
  const products = useProducts();

  return (
    <MarketingSection
      eyebrow="Products"
      title="7T products"
      description="Explore the products available through your 7T account. Plans and pricing are managed centrally."
    >
      <div className="mt-10">
        {products.isLoading ? <LoadingState label="Loading products…" /> : null}
        {products.isError ? <ErrorState error={products.error} onRetry={() => products.refetch()} /> : null}
        {products.data && products.data.length === 0 ? (
          <EmptyState title="No products yet" description="New 7T products will appear here as they launch." />
        ) : null}
        {products.data && products.data.length > 0 ? (
          <div className="grid gap-4 md:grid-cols-2">
            {products.data.map((product) => {
              const lowest = product.plans
                ?.filter((plan) => plan.is_active !== false)
                .map((plan) => Number(plan.monthly_price))
                .filter((value) => Number.isFinite(value));
              const from = lowest && lowest.length ? Math.min(...lowest) : null;
              return (
                <Card key={product.id} className="border-border/80 bg-card/60">
                  <CardHeader className="flex flex-row items-start justify-between gap-3">
                    <div>
                      <CardTitle className="text-lg">{product.name}</CardTitle>
                      <p className="mt-1 text-xs uppercase tracking-wide text-muted-foreground">{product.slug}</p>
                    </div>
                    <Badge variant={product.status === "ACTIVE" ? "success" : "neutral"}>{product.status}</Badge>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <p className="text-sm leading-6 text-muted-foreground">{product.description ?? "No description provided."}</p>
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted-foreground">
                        {from !== null ? `From $${from}` : "Plans available"}
                      </span>
                      <Link href={`/products/${product.slug}`} className={buttonVariants({ variant: "outline", size: "sm" })}>
                        View plans <ArrowRight className="h-4 w-4" />
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        ) : null}
      </div>
    </MarketingSection>
  );
}
