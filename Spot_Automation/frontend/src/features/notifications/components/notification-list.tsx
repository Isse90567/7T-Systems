import { Bell, MailOpen } from "lucide-react";
import { StatusBadge } from "@/components/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { formatDate } from "@/lib/format";
import type { NotificationItem } from "../types";

export function NotificationList({
  notifications,
  onSelect,
  onStatusChange,
  pendingId,
}: {
  notifications: NotificationItem[];
  onSelect: (notification: NotificationItem) => void;
  onStatusChange: (id: string, status: "READ" | "UNREAD") => void;
  pendingId?: string | null;
}) {
  return (
    <div className="space-y-2">
      {notifications.map((notification) => {
        const unread = notification.read_status === "UNREAD";
        return (
          <div
            key={notification.id}
            role="button"
            tabIndex={0}
            className={cn(
              "flex cursor-pointer flex-col gap-2 rounded-lg border p-4 transition-colors hover:bg-muted/40 sm:flex-row sm:items-start sm:justify-between",
              unread ? "border-primary/40 bg-primary/5" : "border-border bg-card",
            )}
            onClick={() => onSelect(notification)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") onSelect(notification);
            }}
          >
            <div className="min-w-0 gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{notification.title}</span>
                <Badge variant="neutral">{notification.notification_type}</Badge>
                <Badge
                  variant={
                    notification.priority === "CRITICAL" ? "danger" : notification.priority === "HIGH" ? "warning" : "neutral"
                  }
                >
                  {notification.priority}
                </Badge>
                <StatusBadge value={notification.read_status} />
              </div>
              <p className="mt-1 text-sm text-muted-foreground">{notification.message}</p>
              <p className="mt-1 text-xs text-muted-foreground">{formatDate(notification.created_at)}</p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              className="shrink-0"
              disabled={pendingId === notification.id}
              onClick={(event) => {
                event.stopPropagation();
                onStatusChange(notification.id, unread ? "READ" : "UNREAD");
              }}
            >
              {unread ? <MailOpen className="h-4 w-4" /> : <Bell className="h-4 w-4" />}
              {unread ? "Mark read" : "Mark unread"}
            </Button>
          </div>
        );
      })}
    </div>
  );
}
