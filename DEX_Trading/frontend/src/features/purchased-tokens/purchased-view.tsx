"use client";

import { useState } from "react";
import { ExternalLink } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { StatusBadge } from "@/components/status-badge";
import { Pagination } from "@/components/pagination";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import { useExecutions } from "@/features/trading/hooks";

export function PurchasedTokensView() {
  const [page, setPage] = useState(1);
  const [token, setToken] = useState("");
  const executions = useExecutions({ status: "SUCCESS", page, limit: 20, token: token || undefined });

  return (
    <div>
      <PageHeader
        title="Purchased Tokens"
        description="Confirmed Solana purchases, with the transaction signature and verified amounts."
        actions={
          <Input
            className="w-56"
            placeholder="Filter by token"
            value={token}
            onChange={(event) => {
              setToken(event.target.value);
              setPage(1);
            }}
          />
        }
      />
      <Card>
        <CardHeader>
          <CardTitle>Confirmed purchases</CardTitle>
        </CardHeader>
        <CardContent>
          {executions.isPending ? (
            <LoadingState label="Loading purchases…" />
          ) : executions.isError ? (
            <ErrorState error={executions.error} onRetry={() => void executions.refetch()} />
          ) : executions.data.items.length === 0 ? (
            <EmptyState
              title="No purchased tokens yet"
              description="Confirmed BUY executions will be listed here with on-chain verification."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Token</TableHead>
                    <TableHead>SOL spent</TableHead>
                    <TableHead>Tokens received</TableHead>
                    <TableHead>Price</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Confirmed</TableHead>
                    <TableHead>Transaction</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {executions.data.items.map((execution) => {
                    const signature =
                      execution.attempts.find((attempt) => attempt.transaction_signature)?.transaction_signature ?? null;
                    return (
                      <TableRow key={execution.id}>
                        <TableCell>
                          <p className="font-medium">{execution.token_symbol || "Unknown"}</p>
                          <p className="font-mono text-xs text-muted-foreground">
                            {execution.token_address.slice(0, 10)}…
                          </p>
                        </TableCell>
                        <TableCell>{formatNumber(execution.actual_sol_spent ?? execution.buy_amount_sol, 4)}</TableCell>
                        <TableCell>{formatNumber(execution.actual_token_received, 4)}</TableCell>
                        <TableCell>{formatNumber(execution.execution_price, 8)}</TableCell>
                        <TableCell>
                          <StatusBadge value={execution.status} />
                        </TableCell>
                        <TableCell className="text-muted-foreground">
                          {formatDate(execution.completed_at ?? execution.created_at)}
                        </TableCell>
                        <TableCell>
                          {signature ? (
                            <a
                              href={`https://solscan.io/tx/${signature}`}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-primary hover:underline"
                            >
                              Solscan
                              <ExternalLink className="h-3.5 w-3.5" />
                            </a>
                          ) : (
                            "—"
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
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
