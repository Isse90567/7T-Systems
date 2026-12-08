"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { notificationsApi } from "./api";
import type { NotificationFilters } from "./types";

export const notificationKeys = {
  all: ["notifications"] as const,
  list: (filters: NotificationFilters) => ["notifications", "list", filters] as const,
  count: ["notifications", "unread-count"] as const,
  detail: (id: string) => ["notifications", "detail", id] as const,
};

export function useNotifications(filters: NotificationFilters) {
  return useQuery({
    queryKey: notificationKeys.list(filters),
    queryFn: async () => notificationsApi.list(filters),
    refetchInterval: 20_000,
    placeholderData: (previous) => previous,
  });
}

export function useNotification(id: string | null) {
  return useQuery({
    queryKey: notificationKeys.detail(id ?? "none"),
    queryFn: async () => (await notificationsApi.get(id as string)).data,
    enabled: Boolean(id),
  });
}

export function useUnreadCount(enabled = true) {
  return useQuery({
    queryKey: notificationKeys.count,
    queryFn: async () => notificationsApi.unreadCount(),
    enabled,
    refetchInterval: 15_000,
    select: (result) => (typeof result.data === "number" ? result.data : result.data.count),
  });
}

export function useSetNotificationStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: "READ" | "UNREAD" }) =>
      notificationsApi.setRead(id, status),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });
}

export function useReadAllNotifications() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => notificationsApi.readAll(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });
}
