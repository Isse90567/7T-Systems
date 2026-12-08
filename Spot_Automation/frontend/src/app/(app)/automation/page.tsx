"use client";

import { useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { DetailList } from "@/components/detail-list";
import { DetailDrawer } from "@/components/detail-drawer";
import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Card } from "@/components/ui/card";
import { formatDate } from "@/lib/format";
import { AutomationStatusCard } from "@/features/automation/components/automation-status-card";
import { CyclesTable } from "@/features/automation/components/cycles-table";
import { useAutomationCycle, useAutomationCycles } from "@/features/automation/hooks";
import type { AutomationCycle } from "@/features/automation/types";

export default function AutomationPage() {
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<AutomationCycle | null>(null);
  const cyclesQuery = useAutomationCycles(page);
  const detailQuery = useAutomationCycle(selected?.id ?? null);
  const cycles = cyclesQuery.data?.data ?? [];

  return (
    <>
      <PageHeader title="Automation" description="Control automatic trading cycles and review their history." />
      <AutomationStatusCard />
      <Card>
        <div className="border-b border-border p-5">
          <h2 className="font-semibold">Cycle history</h2>
          <p className="mt-1 text-sm text-muted-foreground">Every scheduled cycle, including failures and skips.</p>
        </div>
        {cyclesQuery.isPending ? (
          <LoadingState label="Loading cycles…" rows={6} />
        ) : cyclesQuery.isError ? (
          <ErrorState error={cyclesQuery.error} onRetry={() => void cyclesQuery.refetch()} />
        ) : cycles.length === 0 ? (
          <EmptyState title="No cycles yet" description="Cycles will appear here after automation is started." />
        ) : (
          <CyclesTable cycles={cycles} onSelect={setSelected} />
        )}
        <div className="p-4">
          <Pagination pagination={cyclesQuery.data?.pagination ?? null} onPageChange={setPage} />
        </div>
      </Card>
      <DetailDrawer open={Boolean(selected)} title={`Cycle ${selected?.cycle_number ?? ""}`} onClose={() => setSelected(null)}>
        {detailQuery.isError ? (
          <ErrorState error={detailQuery.error} />
        ) : (
          <DetailList
            items={[
              { label: "Status", value: selected?.cycle_status },
              { label: "Cycle number", value: selected?.cycle_number },
              { label: "Scheduled", value: formatDate(detailQuery.data?.scheduled_at ?? selected?.scheduled_at) },
              { label: "Started", value: formatDate(detailQuery.data?.started_at ?? selected?.started_at) },
              { label: "Completed", value: formatDate(detailQuery.data?.completed_at ?? selected?.completed_at) },
              { label: "Error", value: detailQuery.data?.error_details ?? selected?.error_details },
            ]}
          />
        )}
      </DetailDrawer>
    </>
  );
}
