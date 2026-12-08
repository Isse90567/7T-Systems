import Link from "next/link";
import { Check } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getPublicPlans, paymentCurrency, paymentInstructionsMessage, type PublicPlan } from "@/config/pricing";
import { cn } from "@/lib/utils";

export function PublicPricingCard({ plan }: { plan: PublicPlan }) {
  return (
    <Card className={cn("flex h-full flex-col", plan.popular ? "border-primary/60 ring-1 ring-primary/30" : "border-border/80")}>
      <CardHeader className="gap-3">
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-xl">{plan.name}</CardTitle>
          {plan.popular ? <Badge variant="warning">Popular</Badge> : null}
        </div>
        <div>
          <span className="text-3xl font-semibold">${plan.priceUsdt}</span>
          <span className="ml-2 text-sm text-muted-foreground">{paymentCurrency}</span>
          <p className="mt-1 text-sm text-muted-foreground">{plan.durationDays} days of access</p>
        </div>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-5">
        <ul className="space-y-2 text-sm text-muted-foreground">
          {plan.features.map((feature) => (
            <li key={feature} className="flex items-start gap-2">
              <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
              <span>{feature}</span>
            </li>
          ))}
        </ul>
        <p className="text-xs leading-5 text-muted-foreground">{paymentInstructionsMessage}</p>
        <Link href="/signup" className={cn(buttonVariants(), "mt-auto justify-center")}>
          Get Started
        </Link>
      </CardContent>
    </Card>
  );
}

export function PublicPricingGrid() {
  return (
    <div className="grid gap-6 md:grid-cols-3">
      {getPublicPlans().map((plan) => (
        <PublicPricingCard key={plan.id} plan={plan} />
      ))}
    </div>
  );
}
