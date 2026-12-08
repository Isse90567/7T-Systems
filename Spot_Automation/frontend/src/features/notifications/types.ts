export type NotificationType = "TRADING" | "AUTOMATION" | "EXCHANGE" | "SUBSCRIPTION" | "SYSTEM" | "SECURITY";
export type NotificationPriority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type ReadStatus = "READ" | "UNREAD";

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  notification_type: NotificationType;
  priority: NotificationPriority;
  read_status: ReadStatus;
  related_id?: string | null;
  created_at: string;
  read_at?: string | null;
}

export interface NotificationFilters {
  type?: NotificationType | "";
  priority?: NotificationPriority | "";
  read_status?: ReadStatus | "";
  page: number;
  limit: number;
}
