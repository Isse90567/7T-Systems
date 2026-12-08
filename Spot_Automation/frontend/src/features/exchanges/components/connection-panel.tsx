"use client";

import { Activity, PlugZap } from "lucide-react";
import { ErrorState } from "@/components/data-state";
import { DetailList } from "@/components/detail-list";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/format";
import { useConnectionHealth, useConnectionStatus, useTestConnection } from "../hooks";

export function ConnectionPanel({ accountId }: { accountId: string }) {
  const statusQuery = useConnectionStatus(accountId);
  const healthQuery = useConnectionHealth(accountId);
  const test = useTestConnection(accountId);

  return (
    <div className="rounded-md border border-border bg-background/40 p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h4 className="flex items-center gap-2 text-sm font-medium">
          <Activity className="h-4 w-4" />
          Connection
        </h4>
        <Button
          size="sm"
          variant="outline"
          disabled={test.isPending}
          onClick={() => {
            test.mutate(undefined, {
              onSuccess: () => {
                void statusQuery.refetch();
                void healthQuery.refetch();
              },
            });
          }}
        >
          <PlugZap className="h-4 w-4" />
          {test.isPending ? "Testing…" : "Test connection"}
        </Button>
      </div>
      {statusQuery.isError || healthQuery.isError ? (
        <ErrorState error={statusQuery.error ?? healthQuery.error} />
      ) : (
        <DetailList
          items={[
            { label: "Status", value: statusQuery.data?.connection_status ?? "UNKNOWN" },
            { label: "Health", value: healthQuery.data?.health_status ?? healthQuery.data?.status ?? "UNKNOWN" },
            { label: "Last checked", value: formatDate(healthQuery.data?.last_checked_at) },
            {
              label: "API permissions",
              value: test.data?.data.api_permissions_valid === undefined ? "—" : test.data.data.api_permissions_valid ? "Valid" : "Invalid",
            },
            { label: "Last test", value: formatDate(test.data?.data.tested_at) },
          ]}
        />
      )}
      {test.isError ? (
        <p className="mt-3 text-sm text-destructive">
          {test.error instanceof Error ? test.error.message : "Connection test failed."}
        </p>
      ) : null}
    </div>
  );
}
