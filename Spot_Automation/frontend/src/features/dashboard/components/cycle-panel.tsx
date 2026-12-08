import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate } from "@/lib/format";
import type { AutomationMonitoring, AutomationStatus } from "@/features/automation/types";
import { statusOf } from "@/features/automation/types";

export function CyclePanel({
  status,
  monitoring,
}: {
  status?: AutomationStatus;
  monitoring?: AutomationMonitoring;
}) {
  return (
    <Card className="mb-6">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Automation cycles</CardTitle>
        <StatusBadge value={statusOf(status) === "RUNNING" ? monitoring?.health ?? "RUNNING" : statusOf(status)} />
      </CardHeader>
      <CardContent className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-md border border-border bg-background/40 p-3">
          <p className="text-xs uppercase text-muted-foreground">Current cycle</p>
          <p className="mt-1 text-sm">{status?.current_cycle_status ?? (statusOf(status) === "RUNNING" ? "Awaiting cycle" : "—")}</p>
        </div>
        <div className="rounded-md border border-border bg-background/40 p-3">
          <p className="text-xs uppercase text-muted-foreground">Last cycle</p>
          <p className="mt-1 text-sm">{formatDate(monitoring?.last_completed_cycle?.completed_at ?? status?.last_cycle_at)}</p>
        </div>
        <div className="rounded-md border border-border bg-background/40 p-3">
          <p className="text-xs uppercase text-muted-foreground">Next cycle</p>
          <p className="mt-1 text-sm">{formatDate(monitoring?.next_scheduled_cycle ?? status?.next_cycle_at)}</p>
        </div>
      </CardContent>
    </Card>
  );
}
