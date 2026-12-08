"use client";

import { useRouter } from "next/navigation";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeader } from "@/components/page-header";
import { Card } from "@/components/ui/card";
import { useAutomationMonitoring, useAutomationStatus } from "@/features/automation/hooks";
import { statusOf } from "@/features/automation/types";
import { useUnreadCount } from "@/features/notifications/hooks";
import { DecisionsTable } from "@/features/trading/components/decisions-table";
import { useDecisions } from "@/features/trading/hooks";
import type { TradingDecision } from "@/features/trading/types";
import { CyclePanel } from "@/features/dashboard/components/cycle-panel";
import { SummaryCards } from "@/features/dashboard/components/summary-cards";
import { useDashboardSummary } from "@/features/dashboard/hooks";

export default function DashboardPage() {
  const router = useRouter();
  const summaryQuery = useDashboardSummary();
  const automationQuery = useAutomationStatus();
  const monitoringQuery = useAutomationMonitoring();
  const unreadQuery = useUnreadCount();
  const decisionsQuery = useDecisions({ page: 1, limit: 8 });
  const summary = summaryQuery.data;
  const recent = decisionsQuery.data?.data ?? (summary?.raw.recent_decisions as TradingDecision[] | undefined) ?? [];

  return (
    <>
      <PageHeader title="Dashboard" description="Overview of trading, automation and account activity." />

      {summaryQuery.isPending ? (
        <LoadingState label="Loading dashboard…" rows={4} />
      ) : summaryQuery.isError || !summary ? (
        <ErrorState error={summaryQuery.error} onRetry={() => void summaryQuery.refetch()} />
      ) : (
        <SummaryCards
          summary={summary}
          automationStatus={statusOf(automationQuery.data)}
          unread={unreadQuery.data ?? 0}
        />
      )}

      <CyclePanel status={automationQuery.data} monitoring={monitoringQuery.data} />

      <Card>
        <div className="border-b border-border p-5">
          <h2 className="font-semibold">Recent decisions</h2>
          <p className="mt-1 text-sm text-muted-foreground">Latest BUY and NO_TRADE signals from the workflow.</p>
        </div>
        {decisionsQuery.isPending ? (
          <LoadingState label="Loading decisions…" rows={5} />
        ) : decisionsQuery.isError ? (
          <ErrorState error={decisionsQuery.error} onRetry={() => void decisionsQuery.refetch()} />
        ) : recent.length === 0 ? (
          <EmptyState title="No decisions yet" description="Decisions appear after the first trading cycle." />
        ) : (
          <DecisionsTable decisions={recent} onSelect={() => router.push("/trading")} />
        )}
      </Card>
    </>
  );
}
