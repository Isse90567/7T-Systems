"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminApi } from "./api";

export const adminKeys = {
  all: ["admin"] as const,
  monitoring: ["admin", "monitoring"] as const,
  users: (search: string, status: string, page: number) => ["admin", "users", search, status, page] as const,
  access: (id: string) => ["admin", "users", id, "access"] as const,
};

export function usePlatformMonitoring() {
  return useQuery({
    queryKey: adminKeys.monitoring,
    queryFn: async () => (await adminApi.monitoring()).data,
    refetchInterval: 15_000,
  });
}

export function useAdminUsers(search: string, status: string, page: number, enabled = true, limit = 20) {
  return useQuery({
    queryKey: adminKeys.users(search, status, page),
    queryFn: async () => adminApi.users({ search, status, page, limit }),
    enabled,
  });
}

export function useUserAccess(id: string | null) {
  return useQuery({
    queryKey: adminKeys.access(id ?? "none"),
    queryFn: async () => (await adminApi.access(id as string)).data,
    enabled: Boolean(id),
  });
}

export function useUpdateUserRole() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => adminApi.updateRole(id, role),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: adminKeys.all }),
  });
}
