"use client";

import { Bell, BellRing } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { formatDate } from "@/lib/format";
import { useNotifications } from "@/features/trading/hooks";

const TONE = {
  info: "info",
  warning: "warning",
  success: "success",
  error: "danger",
} as const;

export function NotificationsView() {
  const notifications = useNotifications();

  return (
    <div>
      <PageHeader
        title="Notifications"
        description="Trade lifecycle updates generated from your executions."
      />
      {notifications.isPending ? (
        <LoadingState label="Loading notifications…" />
      ) : notifications.isError ? (
        <ErrorState error={notifications.error} onRetry={() => void notifications.refetch()} />
      ) : notifications.data.length === 0 ? (
        <EmptyState
          title="No notifications"
          description="Approval requests, broadcasts, and confirmations will appear here."
        />
      ) : (
        <div className="space-y-3">
          {notifications.data.map((item) => (
            <Card key={item.id}>
              <CardContent className="flex items-start gap-3 p-4">
                <span className="mt-0.5 text-primary">
                  {item.read ? <Bell className="h-5 w-5" /> : <BellRing className="h-5 w-5" />}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-medium">{item.title}</p>
                    <Badge variant={TONE[item.level]}>{item.level}</Badge>
                    {!item.read ? <Badge variant="warning">unread</Badge> : null}
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{item.message}</p>
                  <p className="mt-2 text-xs text-muted-foreground">{formatDate(item.created_at)}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
