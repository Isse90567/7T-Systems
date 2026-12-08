"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { usersApi } from "./api";

export const userKeys = {
  all: ["users"] as const,
  profile: ["users", "me", "profile"] as const,
  account: ["users", "me", "account"] as const,
  preferences: ["users", "me", "preferences"] as const,
  list: (search: string, status: string, page: number) => ["users", "list", search, status, page] as const,
  detail: (id: string) => ["users", "detail", id] as const,
};

export function useProfile() {
  return useQuery({ queryKey: userKeys.profile, queryFn: async () => (await usersApi.profile()).data });
}

export function useAccount() {
  return useQuery({ queryKey: userKeys.account, queryFn: async () => (await usersApi.account()).data });
}

export function usePreferences() {
  return useQuery({ queryKey: userKeys.preferences, queryFn: async () => (await usersApi.preferences()).data });
}

export function useUser(id: string | null) {
  return useQuery({
    queryKey: userKeys.detail(id ?? "none"),
    queryFn: async () => (await usersApi.get(id as string)).data,
    enabled: Boolean(id),
  });
}

export function useUsers(search: string, status: string, page: number, limit = 20) {
  return useQuery({
    queryKey: userKeys.list(search, status, page),
    queryFn: async () => usersApi.list({ search, status, page, limit }),
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: usersApi.updateProfile,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: userKeys.profile }),
  });
}

export function useUpdatePreferences() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: usersApi.updatePreferences,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: userKeys.preferences }),
  });
}

export function useUpdateUserStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) => usersApi.updateStatus(id, status),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: userKeys.all });
    },
  });
}

export function useDeleteUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => usersApi.remove(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: userKeys.all });
    },
  });
}
