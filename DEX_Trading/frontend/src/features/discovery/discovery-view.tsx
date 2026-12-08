"use client";

import { useState } from "react";
import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { Pagination } from "@/components/pagination";
import { StatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import { useDiscoveries } from "@/features/trading/hooks";

export function DiscoveryView() {
  const [page, setPage] = useState(1);
  const [decision, setDecision] = useState("");
  const [token, setToken] = useState("");
  const discoveries = useDiscoveries({ page, limit: 20, decision: decision || undefined, token: token || undefined });

  return (
    <div>
      <PageHeader
        title="Token Discovery"
        description="Live Binance Alpha Solana tokens evaluated against the 7T safety rules."
        actions={
          <div className="flex gap-2">
            <Select
              className="w-40"
              value={decision}
              onChange={(event) => {
                setDecision(event.target.value);
                setPage(1);
              }}
            >
              <option value="">All decisions</option>
              <option value="QUALIFIED">Qualified</option>
              <option value="PENDING">Pending</option>
              <option value="REJECTED">Rejected</option>
            </Select>
            <Input
              className="w-52"
              placeholder="Token symbol or address"
              value={token}
              onChange={(event) => {
                setToken(event.target.value);
                setPage(1);
              }}
            />
          </div>
        }
      />
      <Card>
        <CardHeader>
          <CardTitle>Evaluations</CardTitle>
        </CardHeader>
        <CardContent>
          {discoveries.isPending ? (
            <LoadingState label="Loading evaluations…" />
          ) : discoveries.isError ? (
            <ErrorState error={discoveries.error} onRetry={() => void discoveries.refetch()} />
          ) : discoveries.data.items.length === 0 ? (
            <EmptyState
              title="No evaluations yet"
              description="The discovery worker evaluates new Binance Alpha Solana tokens automatically."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Token</TableHead>
                    <TableHead>Decision</TableHead>
                    <TableHead>Rules</TableHead>
                    <TableHead>Summary</TableHead>
                    <TableHead>Evaluated</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {discoveries.data.items.map((item) => {
                    const failed = item.findings.filter((finding) => finding.result === "FAIL");
                    const warnings = item.findings.filter((finding) => finding.result === "WARNING");
                    return (
                      <TableRow key={item.id}>
                        <TableCell>
                          <p className="font-medium">{item.token_symbol || "Unknown"}</p>
                          <p className="text-xs text-muted-foreground">{item.token_name}</p>
                          <p className="font-mono text-xs text-muted-foreground">{item.token_address}</p>
                        </TableCell>
                        <TableCell>
                          <StatusBadge value={item.decision} />
                        </TableCell>
                        <TableCell>
                          <div className="flex flex-wrap gap-1">
                            <Badge variant="success">{item.findings.length - failed.length - warnings.length} pass</Badge>
                            {warnings.length ? <Badge variant="warning">{warnings.length} warn</Badge> : null}
                            {failed.length ? <Badge variant="danger">{failed.length} fail</Badge> : null}
                          </div>
                        </TableCell>
                        <TableCell className="max-w-80">
                          <p className="text-sm">{item.summary}</p>
                          {failed.length ? (
                            <details className="mt-2 text-xs text-muted-foreground">
                              <summary className="cursor-pointer">Failed rules</summary>
                              <ul className="mt-1 space-y-1">
                                {failed.map((finding) => (
                                  <li key={finding.rule_code}>
                                    <span className="font-mono">{finding.rule_code}</span>: {finding.reason} (observed{" "}
                                    {formatNumber(String(finding.observed_value ?? "—"), 4)})
                                  </li>
                                ))}
                              </ul>
                            </details>
                          ) : null}
                        </TableCell>
                        <TableCell className="text-muted-foreground">{formatDate(item.evaluated_at)}</TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
              <Pagination pagination={discoveries.data.pagination} onPageChange={setPage} />
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
