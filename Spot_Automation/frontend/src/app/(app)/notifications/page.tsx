"use client";

import { useState } from "react";
import { CheckCheck } from "lucide-react";
import { DetailList } from "@/components/detail-list";
import { DetailDrawer } from "@/components/detail-drawer";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/format";
import { NotificationFiltersBar } from "@/features/notifications/components/notification-filters";
import { NotificationList } from "@/features/notifications/components/notification-list";
import { useNotification, useNotifications, useReadAllNotifications, useSetNotificationStatus, useUnreadCount } from "@/features/notifications/hooks";
import type { NotificationFilters, NotificationItem } from "@/features/notifications/types";

export default function NotificationsPage() {
  const [filters, setFilters] = useState<NotificationFilters>({ page: 1, limit: 20 });
  const [selected, setSelected] = useState<NotificationItem | null>(null);
  const [statusMessage, setStatusMessage] = useState("");
  const query = useNotifications(filters);
  const countQuery = useUnreadCount();
  const detailQuery = useNotification(selected?.id ?? null);
  const setStatus = useSetNotificationStatus();
  const readAll = useReadAllNotifications();
  const notifications = query.data?.data ?? [];

  return (
    <>
      <PageHeader
        title="Notifications"
        description="Trading, automation and account events."
        actions={
          <>
            <Badge variant="danger">{countQuery.data ?? 0} unread</Badge>
            <Button
              variant="outline"
              size="sm"
              disabled={readAll.isPending}
              onClick={() => {
                setStatusMessage("");
                readAll.mutate(undefined, {
                  onSuccess: () => setStatusMessage("All notifications marked as read."),
                  onError: (error) => setStatusMessage(error instanceof Error ? error.message : "Could not update notifications."),
                });
              }}
            >
              <CheckCheck className="h-4 w-4" />
              Mark all read
            </Button>
          </>
        }
      />

      <NotificationFiltersBar filters={filters} onChange={(patch) => setFilters((current) => ({ ...current, ...patch }))} />
      {statusMessage ? <p className="mb-3 text-sm text-muted-foreground">{statusMessage}</p> : null}

      {query.isPending ? (
        <LoadingState label="Loading notifications…" rows={5} />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : notifications.length === 0 ? (
        <EmptyState title="No notifications" description="Notifications from all features will appear here." />
      ) : (
        <NotificationList
          notifications={notifications}
          pendingId={setStatus.isPending ? setStatus.variables?.id ?? null : null}
          onSelect={setSelected}
          onStatusChange={(id, status) => {
            setStatusMessage("");
            setStatus.mutate(
              { id, status },
              { onError: (error) => setStatusMessage(error instanceof Error ? error.message : "Could not update notification.") },
            );
          }}
        />
      )}
      <Pagination pagination={query.data?.pagination ?? null} onPageChange={(page) => setFilters((current) => ({ ...current, page }))} />

      <DetailDrawer open={Boolean(selected)} title={selected?.title ?? "Notification"} onClose={() => setSelected(null)}>
        {detailQuery.isError ? (
          <ErrorState error={detailQuery.error} />
        ) : (
          <DetailList
            items={[
              { label: "Type", value: detailQuery.data?.notification_type ?? selected?.notification_type },
              { label: "Priority", value: detailQuery.data?.priority ?? selected?.priority },
              { label: "Read status", value: detailQuery.data?.read_status ?? selected?.read_status },
              { label: "Created", value: formatDate(detailQuery.data?.created_at ?? selected?.created_at) },
              { label: "Read at", value: formatDate(detailQuery.data?.read_at ?? selected?.read_at) },
              { label: "Message", value: detailQuery.data?.message ?? selected?.message },
            ]}
          />
        )}
      </DetailDrawer>
    </>
  );
}
