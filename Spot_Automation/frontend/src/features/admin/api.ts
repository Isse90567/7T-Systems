import { apiFetch } from "@/lib/api";
import type { AdminUser, PlatformMonitoring, UserAccess } from "./types";

export const adminApi = {
  users: (params: { search?: string; status?: string; page: number; limit: number }) =>
    apiFetch<AdminUser[]>("/admin/users", { params }),
  monitoring: () => apiFetch<PlatformMonitoring>("/admin/monitoring"),
  access: (id: string) => apiFetch<UserAccess>(`/admin/users/${id}/access`),
  updateRole: (id: string, role: string) =>
    apiFetch<UserAccess>(`/admin/users/${id}/role`, { method: "PATCH", body: { role } }),
};
