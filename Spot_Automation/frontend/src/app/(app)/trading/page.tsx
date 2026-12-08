"use client";

import { useMemo, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { DetailList } from "@/components/detail-list";
import { DetailDrawer } from "@/components/detail-drawer";
import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { formatDate, formatNumber } from "@/lib/format";
import { useDecision, useDecisions, useExecution, useExecutions, useTradingPairs } from "@/features/trading/hooks";
import { DecisionsTable } from "@/features/trading/components/decisions-table";
import { ExecutionsTable } from "@/features/trading/components/executions-table";
import { TradingFilters } from "@/features/trading/components/trading-filters";
import type { DecisionFilters, ExecutionFilters, TradeExecution, TradingDecision } from "@/features/trading/types";

type Tab = "decisions" | "executions";

export default function TradingPage() {
  const [tab, setTab] = useState<Tab>("decisions");
  const [decisionFilters, setDecisionFilters] = useState<DecisionFilters>({ page: 1, limit: 20 });
  const [executionFilters, setExecutionFilters] = useState<ExecutionFilters>({ page: 1, limit: 20 });
  const [selectedDecision, setSelectedDecision] = useState<TradingDecision | null>(null);
  const [selectedExecution, setSelectedExecution] = useState<TradeExecution | null>(null);

  const pairsQuery = useTradingPairs();
  const decisionsQuery = useDecisions(decisionFilters);
  const executionsQuery = useExecutions(executionFilters);
  const decisionDetail = useDecision(selectedDecision?.id ?? null);
  const executionDetail = useExecution(selectedExecution?.id ?? null);
  const symbols = useMemo(() => (pairsQuery.data ?? []).map((pair) => pair.symbol), [pairsQuery.data]);

  const activeQuery = tab === "decisions" ? decisionsQuery : executionsQuery;
  const items = activeQuery.data?.data ?? [];

  return (
    <>
      <PageHeader title="Trading" description="Decisions and executions produced by the trading workflow." />

      <div className="mb-4 flex gap-2">
        <Button variant={tab === "decisions" ? "default" : "outline"} onClick={() => setTab("decisions")}>
          Decisions
        </Button>
        <Button variant={tab === "executions" ? "default" : "outline"} onClick={() => setTab("executions")}>
          Executions
        </Button>
      </div>

      <TradingFilters
        mode={tab}
        filters={tab === "decisions" ? decisionFilters : executionFilters}
        symbols={symbols}
        onChange={(patch) => {
          if (tab === "decisions") setDecisionFilters((current) => ({ ...current, ...patch, page: 1 }));
          else setExecutionFilters((current) => ({ ...current, ...patch, page: 1 }));
        }}
      />

      <Card>
        {activeQuery.isPending ? (
          <LoadingState label={`Loading ${tab}…`} rows={6} />
        ) : activeQuery.isError ? (
          <ErrorState error={activeQuery.error} onRetry={() => void activeQuery.refetch()} />
        ) : items.length === 0 ? (
          <EmptyState title={`No ${tab} found`} description="Try changing the filters or check back after the next trading cycle." />
        ) : tab === "decisions" ? (
          <DecisionsTable decisions={items as TradingDecision[]} onSelect={setSelectedDecision} />
        ) : (
          <ExecutionsTable executions={items as TradeExecution[]} onSelect={setSelectedExecution} />
        )}
        <div className="p-4">
          <Pagination
            pagination={activeQuery.data?.pagination ?? null}
            onPageChange={(page) => {
              if (tab === "decisions") setDecisionFilters((current) => ({ ...current, page }));
              else setExecutionFilters((current) => ({ ...current, page }));
            }}
          />
        </div>
      </Card>

      <DetailDrawer
        open={Boolean(selectedDecision)}
        title={`Decision ${selectedDecision?.symbol ?? ""}`}
        onClose={() => setSelectedDecision(null)}
      >
        {decisionDetail.isError ? (
          <ErrorState error={decisionDetail.error} />
        ) : (
          <DetailList
            items={[
              { label: "Decision", value: selectedDecision?.decision_type },
              { label: "Symbol", value: selectedDecision?.symbol },
              { label: "Entry price", value: formatNumber(decisionDetail.data?.entry_price ?? selectedDecision?.entry_price) },
              { label: "Stop loss", value: formatNumber(decisionDetail.data?.stop_loss ?? selectedDecision?.stop_loss) },
              { label: "Take profit", value: formatNumber(decisionDetail.data?.take_profit ?? selectedDecision?.take_profit) },
              { label: "Risk / reward", value: formatNumber(decisionDetail.data?.risk_reward ?? selectedDecision?.risk_reward) },
              { label: "Created", value: formatDate(decisionDetail.data?.created_at ?? selectedDecision?.created_at) },
              { label: "Reason", value: decisionDetail.data?.rejection_reason ?? selectedDecision?.rejection_reason },
              { label: "Workflow run", value: decisionDetail.data?.workflow_run_id ?? selectedDecision?.workflow_run_id },
            ]}
          />
        )}
      </DetailDrawer>

      <DetailDrawer
        open={Boolean(selectedExecution)}
        title={`Execution ${selectedExecution?.symbol ?? ""}`}
        onClose={() => setSelectedExecution(null)}
      >
        {executionDetail.isError ? (
          <ErrorState error={executionDetail.error} />
        ) : (
          <DetailList
            items={[
              { label: "Status", value: selectedExecution?.execution_status },
              { label: "Symbol", value: selectedExecution?.symbol },
              { label: "Requested quantity", value: formatNumber(executionDetail.data?.requested_quantity ?? selectedExecution?.requested_quantity, 6) },
              { label: "Filled quantity", value: formatNumber(executionDetail.data?.filled_quantity ?? selectedExecution?.filled_quantity, 6) },
              { label: "Average price", value: formatNumber(executionDetail.data?.average_entry_price ?? selectedExecution?.average_entry_price) },
              { label: "Execution price", value: formatNumber(executionDetail.data?.actual_execution_price ?? selectedExecution?.actual_execution_price) },
              { label: "Fee", value: formatNumber(executionDetail.data?.execution_fee ?? selectedExecution?.execution_fee, 6) },
              { label: "Order ID", value: executionDetail.data?.binance_order_id ?? selectedExecution?.binance_order_id },
              { label: "Executed", value: formatDate(executionDetail.data?.executed_at ?? selectedExecution?.executed_at) },
              { label: "Error", value: executionDetail.data?.error_details ?? selectedExecution?.error_details },
            ]}
          />
        )}
      </DetailDrawer>
    </>
  );
}
