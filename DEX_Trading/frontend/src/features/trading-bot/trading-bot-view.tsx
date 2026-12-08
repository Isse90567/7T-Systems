"use client";

import { useState } from "react";
import { Bot, Settings2, ShieldAlert } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { StatusBadge } from "@/components/status-badge";
import { Pagination } from "@/components/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import { ApproveButton } from "@/features/trading/approve-button";
import { useExecutions, useSetTrading, useStatus } from "@/features/trading/hooks";

export function TradingBotView() {
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const status = useStatus();
  const executions = useExecutions({ page, limit: 20, status: statusFilter || undefined });
  const setTrading = useSetTrading();

  if (status.isPending) return <LoadingState label="Loading trading bot…" />;
  if (status.isError) return <ErrorState error={status.error} onRetry={() => void status.refetch()} />;
  const data = status.data;

  return (
    <div>
      <PageHeader
        title="Trading Bot"
        description="Every BUY requires your manual wallet approval. 7T never holds your keys."
        actions={
          <>
            <StatusBadge value={data.bot_status} />
            <Button
              variant={data.auto_trading_enabled ? "outline" : "default"}
              disabled={setTrading.isPending}
              onClick={() => setTrading.mutate(!data.auto_trading_enabled)}
            >
              {setTrading.isPending ? "Updating…" : data.auto_trading_enabled ? "Pause bot" : "Enable bot"}
            </Button>
          </>
        }
      />

      <div className="mb-5 grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bot className="h-4 w-4" />
              Bot state
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Status</span>
              <Badge variant={data.bot_status === "ACTIVE" ? "success" : "neutral"}>{data.bot_status}</Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Auto trading</span>
              <Badge variant={data.auto_trading_enabled ? "success" : "neutral"}>
                {data.auto_trading_enabled ? "ON" : "OFF"}
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Pending</span>
              <span>{data.summary.pending}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Purchased</span>
              <span>{data.summary.tokens_purchased}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings2 className="h-4 w-4" />
              Execution rules
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Rule version</span>
              <span className="font-mono text-xs">{data.config.rule_version}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Buy size</span>
              <span>{formatNumber(data.config.buy_amount_sol, 4)} SOL</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Max slippage</span>
              <span>{formatNumber(data.config.max_slippage_percent, 2)}%</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Max price impact</span>
              <span>{formatNumber(data.config.max_price_impact_percent, 2)}%</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4" />
              Readiness
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {data.readiness.ready ? (
              <p className="text-emerald-400">All execution checks passed.</p>
            ) : (
              data.readiness.reasons.map((reason) => (
                <p key={reason} className="text-muted-foreground">
                  • {reason}
                </p>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex-row items-center justify-between">
          <CardTitle>Executions</CardTitle>
          <Select
            className="w-48"
            value={statusFilter}
            onChange={(event) => {
              setStatusFilter(event.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            <option value="PENDING">Pending</option>
            <option value="AWAITING_APPROVAL">Awaiting approval</option>
            <option value="AWAITING_SIGNATURE">Awaiting signature</option>
            <option value="PROCESSING">Processing</option>
            <option value="SUCCESS">Success</option>
            <option value="FAILED">Failed</option>
            <option value="EXPIRED">Expired</option>
          </Select>
        </CardHeader>
        <CardContent>
          {executions.isPending ? (
            <LoadingState label="Loading executions…" />
          ) : executions.isError ? (
            <ErrorState error={executions.error} onRetry={() => void executions.refetch()} />
          ) : executions.data.items.length === 0 ? (
            <EmptyState
              title="No executions"
              description="When a token passes the 7T rules, a trade appears here for manual approval."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Token</TableHead>
                    <TableHead>Buy</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Failure</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {executions.data.items.map((execution) => (
                    <TableRow key={execution.id}>
                      <TableCell>
                        <p className="font-medium">{execution.token_symbol || "Unknown"}</p>
                        <p className="font-mono text-xs text-muted-foreground">{execution.token_address}</p>
                      </TableCell>
                      <TableCell>{formatNumber(execution.buy_amount_sol, 4)} SOL</TableCell>
                      <TableCell>
                        <StatusBadge value={execution.status} />
                      </TableCell>
                      <TableCell className="max-w-56 truncate text-xs text-muted-foreground">
                        {execution.failure_reason ?? "—"}
                      </TableCell>
                      <TableCell className="text-muted-foreground">{formatDate(execution.created_at)}</TableCell>
                      <TableCell className="text-right">
                        <ApproveButton execution={execution} />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <Pagination pagination={executions.data.pagination} onPageChange={setPage} />
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
