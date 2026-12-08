"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { exchangesApi } from "./api";

export const exchangeKeys = {
  all: ["exchanges"] as const,
  providers: ["exchanges", "providers"] as const,
  accounts: (page: number, limit: number) => ["exchanges", "accounts", page, limit] as const,
  credentials: (id: string) => ["exchanges", "accounts", id, "credentials"] as const,
  connection: (id: string) => ["exchanges", "accounts", id, "connection"] as const,
  health: (id: string) => ["exchanges", "accounts", id, "health"] as const,
};

export function useProviders() {
  return useQuery({
    queryKey: exchangeKeys.providers,
    queryFn: async () => (await exchangesApi.providers()).data,
    staleTime: 300_000,
  });
}

export function useExchangeAccounts(page: number, limit = 20) {
  return useQuery({
    queryKey: exchangeKeys.accounts(page, limit),
    queryFn: async () => exchangesApi.accounts({ page, limit }),
    refetchInterval: 30_000,
  });
}

export function useCredentialStatus(accountId: string) {
  return useQuery({
    queryKey: exchangeKeys.credentials(accountId),
    queryFn: async () => (await exchangesApi.credentialStatus(accountId)).data,
    enabled: Boolean(accountId),
    refetchInterval: 30_000,
  });
}

export function useConnectionStatus(accountId: string) {
  return useQuery({
    queryKey: exchangeKeys.connection(accountId),
    queryFn: async () => (await exchangesApi.connectionStatus(accountId)).data,
    enabled: Boolean(accountId),
    refetchInterval: 30_000,
  });
}

export function useConnectionHealth(accountId: string) {
  return useQuery({
    queryKey: exchangeKeys.health(accountId),
    queryFn: async () => (await exchangesApi.connectionHealth(accountId)).data,
    enabled: Boolean(accountId),
    refetchInterval: 30_000,
  });
}

function useAccountMutation<TVariables, TData>(mutationFn: (variables: TVariables) => Promise<TData>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: exchangeKeys.all });
    },
  });
}

export function useCreateAccount() {
  return useAccountMutation(exchangesApi.createAccount);
}

export function useUpdateAccount(id: string) {
  return useAccountMutation((body: { account_name: string }) => exchangesApi.updateAccount(id, body));
}

export function useDeleteAccount() {
  return useAccountMutation((id: string) => exchangesApi.deleteAccount(id));
}

export function useSaveCredentials(id: string) {
  return useAccountMutation((body: { api_key: string; api_secret: string }) => exchangesApi.saveCredentials(id, body));
}

export function useDeleteCredentials(id: string) {
  return useAccountMutation(() => exchangesApi.deleteCredentials(id));
}

export function useTestConnection(id: string) {
  return useAccountMutation(() => exchangesApi.testConnection(id));
}
