import { Activity, Bell, Bot, Layers3, TrendingUp } from "lucide-react";
import { StatusBadge } from "@/components/status-badge";
import { Card } from "@/components/ui/card";
import { formatNumber } from "@/lib/format";
import type { DashboardSummary } from "../types";

export function SummaryCards({
  summary,
  automationStatus,
  unread,
}: {
  summary: DashboardSummary;
  automationStatus: string;
  unread: number;
}) {
  const cards = [
    { label: "Decisions", value: formatNumber(summary.decisions, 0), icon: TrendingUp },
    { label: "Executions", value: formatNumber(summary.executions, 0), icon: Activity },
    { label: "Open positions", value: formatNumber(summary.openPositions, 0), icon: Layers3 },
    { label: "Automation", value: <StatusBadge value={automationStatus} />, icon: Bot },
    { label: "Unread notifications", value: formatNumber(unread, 0), icon: Bell },
  ];

  return (
    <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <Card key={card.label} className="p-5">
            <div className="flex items-center justify-between text-muted-foreground">
              <span className="text-xs uppercase tracking-wide">{card.label}</span>
              <Icon className="h-4 w-4" />
            </div>
            <div className="mt-3 text-2xl font-semibold">{card.value}</div>
          </Card>
        );
      })}
    </div>
  );
}
