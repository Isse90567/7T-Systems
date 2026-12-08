"use client";

import { useState } from "react";
import { Check } from "lucide-react";
import { StatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatNumber } from "@/lib/format";
import { useSubscribe } from "../hooks";
import { planId, type SubscriptionPlan } from "../types";

export function PlanCard({ plan }: { plan: SubscriptionPlan }) {
  const [message, setMessage] = useState("");
  const subscribe = useSubscribe();
  const price = plan.price ?? plan.monthly_price ?? 0;

  return (
    <Card className="flex flex-col">
      <CardHeader>
        <div className="flex items-start justify-between gap-2">
          <CardTitle>{plan.name}</CardTitle>
          <StatusBadge value={plan.status ?? (plan.is_active === false ? "INACTIVE" : "ACTIVE")} />
        </div>
        <CardDescription>{plan.description ?? "Automated trading subscription"}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-4">
        <div>
          <span className="text-3xl font-semibold">{formatNumber(price)}</span>
          <span className="ml-1 text-sm text-muted-foreground">{plan.currency}</span>
          <p className="mt-1 text-xs text-muted-foreground">
            {plan.duration_days} days · {plan.network ?? "BSC"}
          </p>
        </div>
        <div className="space-y-1 text-sm text-muted-foreground">
          {(plan.installments ?? []).map((installment) => (
            <div key={installment.part ?? installment.installment_number ?? 0} className="flex items-center gap-2">
              <Check className="h-3 w-3 text-primary" />
              <span>
                Part {installment.part ?? installment.installment_number}: {formatNumber(installment.amount)}{" "}
                {plan.currency} / {installment.duration_days} days
              </span>
            </div>
          ))}
        </div>
        {message ? <p className="text-xs text-muted-foreground">{message}</p> : null}
        <Button
          className="mt-auto"
          disabled={subscribe.isPending || plan.is_active === false || !planId(plan)}
          onClick={() => {
            setMessage("");
            subscribe.mutate(planId(plan), {
              onSuccess: () => setMessage("Subscription started. Complete the first installment below."),
              onError: (error) => setMessage(error instanceof Error ? error.message : "Could not start subscription."),
            });
          }}
        >
          Subscribe
        </Button>
        <Badge variant="neutral" className="self-start">
          Blockchain transfer only
        </Badge>
      </CardContent>
    </Card>
  );
}
