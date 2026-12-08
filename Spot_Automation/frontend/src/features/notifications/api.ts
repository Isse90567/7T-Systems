import { apiFetch } from "@/lib/api";
import type { NotificationFilters, NotificationItem, ReadStatus } from "./types";

export const notificationsApi = {
  list: (filters: NotificationFilters) =>
    apiFetch<NotificationItem[]>("/notifications", { params: { ...filters } }),
  unreadCount: () => apiFetch<number | { count: number }>("/notifications/unread/count"),
  get: (id: string) => apiFetch<NotificationItem>(`/notifications/${id}`),
  setRead: (id: string, status: Extract<ReadStatus, "READ" | "UNREAD">) =>
    apiFetch<NotificationItem>(`/notifications/${id}/${status.toLowerCase()}`, { method: "PATCH" }),
  readAll: () => apiFetch<{ updated?: number }>("/notifications/read-all", { method: "PATCH" }),
};
