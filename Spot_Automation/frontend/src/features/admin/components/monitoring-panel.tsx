"use client";

import { ErrorState, LoadingState } from "@/components/data-state";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatNumber } from "@/lib/format";
import { usePlatformMonitoring } from "../hooks";

export function MonitoringPanel() {
  const monitoring = usePlatformMonitoring();

  if (monitoring.isPending && !monitoring.data) {
    return <LoadingState label="Loading platform monitoring…" rows={3} />;
  }
  if (monitoring.isError) {
    return <ErrorState error={monitoring.error} onRetry={() => void monitoring.refetch()} />;
  }

  const data = monitoring.data;
  const cards = [
    { label: "Automation instances", value: data?.automation_instances },
    { label: "Running automations", value: data?.running_automations },
    { label: "Cycles", value: data?.cycles },
    { label: "Running cycles", value: data?.running_cycles },
    { label: "Failed cycles", value: data?.failed_cycles },
    { label: "Cancelled cycles", value: data?.cancelled_cycles },
    { label: "Completed with errors", value: data?.completed_with_errors_cycles },
    { label: "Decisions", value: data?.decisions },
    { label: "Executions", value: data?.executions },
    { label: "Open positions", value: data?.open_positions },
    { label: "Notifications", value: data?.notifications },
  ];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Platform monitoring</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map((card) => (
            <div key={card.label} className="rounded-md border border-border bg-background/40 p-3">
              <p className="text-xs uppercase text-muted-foreground">{card.label}</p>
              <p className="mt-1 text-xl font-semibold">{formatNumber(card.value, 0)}</p>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
