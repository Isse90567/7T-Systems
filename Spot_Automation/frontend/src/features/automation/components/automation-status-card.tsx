"use client";

import { useState } from "react";
import { Play, Square } from "lucide-react";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { ErrorState, LoadingState } from "@/components/data-state";
import { StatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate, formatNumber, readCount } from "@/lib/format";
import { useAutomationMonitoring, useAutomationStatus, useStartAutomation, useStopAutomation } from "../hooks";
import { statusOf } from "../types";

export function AutomationStatusCard() {
  const statusQuery = useAutomationStatus();
  const monitoringQuery = useAutomationMonitoring();
  const start = useStartAutomation();
  const stop = useStopAutomation();
  const [confirmAction, setConfirmAction] = useState<"start" | "stop" | null>(null);

  const status = statusOf(statusQuery.data);
  const running = status === "RUNNING";
  const monitoring = monitoringQuery.data;
  const failed = readCount(monitoring, ["failed_cycles", "failed", "failedCycles"]);
  const skipped = readCount(monitoring, ["skipped_cycles", "skipped", "skippedCycles"]);

  if (statusQuery.isPending && !statusQuery.data) return <LoadingState label="Loading automation status…" rows={3} />;
  if (statusQuery.isError) return <ErrorState error={statusQuery.error} onRetry={() => void statusQuery.refetch()} />;

  const pending = start.isPending || stop.isPending;

  return (
    <>
      <Card className="mb-6">
        <CardHeader className="flex flex-row items-start justify-between gap-4">
          <div>
            <CardTitle>Automation status</CardTitle>
            <CardDescription>Trading cycles run automatically every 20 minutes.</CardDescription>
          </div>
          <div className="flex items-center gap-3">
            <StatusBadge value={status} />
            {running ? (
              <Badge variant="neutral">{formatNumber(failed, 0)} failed</Badge>
            ) : null}
          </div>
        </CardHeader>
        <CardContent>
          <div className="mb-5 flex flex-wrap gap-2">
            {running ? (
              <Button variant="destructive" onClick={() => setConfirmAction("stop")} disabled={pending}>
                <Square className="h-4 w-4" />
                Stop automation
              </Button>
            ) : (
              <Button onClick={() => setConfirmAction("start")} disabled={pending}>
                <Play className="h-4 w-4" />
                Start automation
              </Button>
            )}
          </div>
          <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-md border border-border bg-background/40 p-3">
              <dt className="text-xs uppercase text-muted-foreground">Current cycle</dt>
              <dd className="mt-1 text-sm">{statusQuery.data?.current_cycle_status ?? (running ? "Awaiting cycle" : "—")}</dd>
            </div>
            <div className="rounded-md border border-border bg-background/40 p-3">
              <dt className="text-xs uppercase text-muted-foreground">Last cycle</dt>
              <dd className="mt-1 text-sm">
                {formatDate(monitoring?.last_completed_cycle?.completed_at ?? statusQuery.data?.last_cycle_at)}
              </dd>
            </div>
            <div className="rounded-md border border-border bg-background/40 p-3">
              <dt className="text-xs uppercase text-muted-foreground">Next cycle</dt>
              <dd className="mt-1 text-sm">
                {formatDate(monitoring?.next_scheduled_cycle ?? statusQuery.data?.next_cycle_at)}
              </dd>
            </div>
            <div className="rounded-md border border-border bg-background/40 p-3">
              <dt className="text-xs uppercase text-muted-foreground">Failed / skipped</dt>
              <dd className="mt-1 text-sm">
                {formatNumber(failed, 0)} / {formatNumber(skipped, 0)}
              </dd>
            </div>
          </dl>
          {start.isError || stop.isError ? (
            <p className="mt-4 text-sm text-destructive">
              {start.error instanceof Error ? start.error.message : stop.error instanceof Error ? stop.error.message : "Action failed."}
            </p>
          ) : null}
        </CardContent>
      </Card>
      <ConfirmDialog
        open={confirmAction !== null}
        title={confirmAction === "start" ? "Start automation?" : "Stop automation?"}
        description={
          confirmAction === "start"
            ? "Automatic trading cycles will begin on the next scheduled interval."
            : "No new cycles will start. An in-progress cycle follows the backend safety rules."
        }
        confirmLabel={confirmAction === "start" ? "Start" : "Stop"}
        loading={pending}
        onCancel={() => setConfirmAction(null)}
        onConfirm={() => {
          const action = confirmAction === "start" ? start : stop;
          action.mutate(undefined, {
            onSuccess: () => setConfirmAction(null),
          });
        }}
      />
    </>
  );
}
