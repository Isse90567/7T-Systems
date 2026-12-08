"use client";

import Link from "next/link";
import { Activity, Bot, Coins, ShieldCheck, Wallet } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { LoadingState, ErrorState, EmptyState } from "@/components/data-state";
import { StatusBadge } from "@/components/status-badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import { ApproveButton } from "@/features/trading/approve-button";
import { useDashboard, useSetTrading } from "@/features/trading/hooks";

export function DashboardView() {
  const dashboard = useDashboard();
  const setTrading = useSetTrading();

  if (dashboard.isPending) return <LoadingState label="Loading dashboard…" rows={5} />;
  if (dashboard.isError) return <ErrorState error={dashboard.error} onRetry={() => void dashboard.refetch()} />;
  const status = dashboard.data.status;
  const summary = status.summary;

  const cards = [
    { label: "Purchased tokens", value: summary.tokens_purchased, icon: Coins },
    { label: "Successful trades", value: summary.successful, icon: Activity },
    { label: "Pending approvals", value: summary.pending, icon: ShieldCheck },
    { label: "Failed trades", value: summary.failed, icon: Bot },
  ];

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Your 7T trading workspace at a glance."
        actions={
          <>
            <StatusBadge value={status.bot_status} />
            <Button
              variant={status.auto_trading_enabled ? "outline" : "default"}
              disabled={setTrading.isPending}
              onClick={() => setTrading.mutate(!status.auto_trading_enabled)}
            >
              {setTrading.isPending ? "Updating…" : status.auto_trading_enabled ? "Pause auto trading" : "Enable auto trading"}
            </Button>
          </>
        }
      />

      {!status.readiness.ready ? (
        <Card className="mb-5 border-amber-500/40 bg-amber-500/10 p-4">
          <p className="text-sm font-medium text-amber-300">Trading is not fully ready</p>
          <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
            {status.readiness.reasons.map((reason) => (
              <li key={reason}>• {reason}</li>
            ))}
          </ul>
        </Card>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((item) => (
          <Card key={item.label}>
            <CardContent className="flex items-center justify-between p-5">
              <div>
                <p className="text-sm text-muted-foreground">{item.label}</p>
                <p className="mt-1 text-2xl font-semibold">{item.value}</p>
              </div>
              <item.icon className="h-8 w-8 text-primary/70" />
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle>Recent executions</CardTitle>
            <Link href="/trading-bot" className={buttonVariants({ variant: "ghost", size: "sm" })}>
              View all
            </Link>
          </CardHeader>
          <CardContent>
            {dashboard.data.recent_executions.length === 0 ? (
              <EmptyState
                title="No trades yet"
                description="Qualified tokens discovered by 7T will appear here for wallet approval."
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Token</TableHead>
                    <TableHead>Amount</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {dashboard.data.recent_executions.map((execution) => (
                    <TableRow key={execution.id}>
                      <TableCell>
                        <p className="font-medium">{execution.token_symbol || "Unknown"}</p>
                        <p className="font-mono text-xs text-muted-foreground">
                          {execution.token_address.slice(0, 8)}…{execution.token_address.slice(-4)}
                        </p>
                      </TableCell>
                      <TableCell>{formatNumber(execution.buy_amount_sol, 4)} SOL</TableCell>
                      <TableCell>
                        <StatusBadge value={execution.status} />
                      </TableCell>
                      <TableCell className="text-muted-foreground">{formatDate(execution.created_at)}</TableCell>
                      <TableCell className="text-right">
                        <ApproveButton execution={execution} />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wallet className="h-4 w-4" />
              Trading setup
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Wallet</span>
              <Badge variant={status.wallet?.wallet_status === "CONNECTED" ? "success" : "warning"}>
                {status.wallet?.wallet_status ?? "NOT CONNECTED"}
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Live trading</span>
              <Badge variant={status.live_trading_enabled ? "success" : "danger"}>
                {status.live_trading_enabled ? "Enabled" : "Disabled"}
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Web3 API</span>
              <Badge variant={status.web3_configured ? "success" : "danger"}>
                {status.web3_configured ? "Configured" : "Missing"}
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Buy size</span>
              <span>{formatNumber(status.config.buy_amount_sol, 4)} SOL</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Max slippage</span>
              <span>{formatNumber(status.config.max_slippage_percent, 2)}%</span>
            </div>
            <Link href="/wallet" className={buttonVariants({ variant: "outline" })}>
              Manage wallet
            </Link>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
