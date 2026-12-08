import { apiFetch } from "@/lib/api";
import type { ManagedUser, UserAccount, UserDetail, UserPreferences, UserProfile } from "./types";

export const usersApi = {
  profile: () => apiFetch<UserProfile>("/users/me/profile"),
  updateProfile: (body: { full_name: string; phone: string | null; profile_picture: string | null }) =>
    apiFetch<UserProfile>("/users/me/profile", { method: "PATCH", body }),
  account: () => apiFetch<UserAccount>("/users/me/account"),
  updateStatus: (id: string, status: string) =>
    apiFetch<UserAccount>(`/users/${id}/status`, { method: "PATCH", body: { status } }),
  remove: (id: string) => apiFetch<unknown>(`/users/${id}`, { method: "DELETE" }),
  preferences: () => apiFetch<UserPreferences>("/users/me/preferences"),
  updatePreferences: (body: UserPreferences) =>
    apiFetch<UserPreferences>("/users/me/preferences", { method: "PATCH", body }),
  list: (params: { search?: string; status?: string; page: number; limit: number }) =>
    apiFetch<ManagedUser[]>("/users", { params }),
  get: (id: string) => apiFetch<UserDetail>(`/users/${id}`),
};
