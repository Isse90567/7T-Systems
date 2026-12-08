"use client";

import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { websocketUrl } from "@/lib/api";
import { useAuthStore } from "@/stores/auth-store";
import { tradingApi } from "./api";

export const tradingKeys = {
  status: ["trading", "status"] as const,
  dashboard: ["trading", "dashboard"] as const,
  wallet: ["trading", "wallet"] as const,
  balance: ["trading", "balance"] as const,
  executions: (filters: Record<string, unknown>) => ["trading", "executions", filters] as const,
  execution: (id: string) => ["trading", "execution", id] as const,
  discoveries: (filters: Record<string, unknown>) => ["trading", "discoveries", filters] as const,
  notifications: ["trading", "notifications"] as const,
};

export function useStatus() {
  return useQuery({ queryKey: tradingKeys.status, queryFn: async () => (await tradingApi.status()).data });
}

export function useDashboard() {
  return useQuery({ queryKey: tradingKeys.dashboard, queryFn: async () => (await tradingApi.dashboard()).data });
}

export function useWallet() {
  return useQuery({ queryKey: tradingKeys.wallet, queryFn: async () => (await tradingApi.wallet()).data });
}

export function useBalance(enabled = true) {
  return useQuery({
    queryKey: tradingKeys.balance,
    queryFn: async () => (await tradingApi.balance()).data,
    enabled,
    retry: false,
  });
}

export function useExecutions(filters: {
  status?: string;
  token?: string;
  page?: number;
  limit?: number;
  start_date?: string;
  end_date?: string;
}) {
  return useQuery({
    queryKey: tradingKeys.executions(filters),
    queryFn: async () => {
      const response = await tradingApi.executions(filters);
      return { items: response.data, pagination: response.pagination ?? null };
    },
  });
}

export function useDiscoveries(filters: { decision?: string; token?: string; page?: number; limit?: number }) {
  return useQuery({
    queryKey: tradingKeys.discoveries(filters),
    queryFn: async () => {
      const response = await tradingApi.discoveries(filters);
      return { items: response.data, pagination: response.pagination ?? null };
    },
  });
}

export function useNotifications() {
  return useQuery({
    queryKey: tradingKeys.notifications,
    queryFn: async () => (await tradingApi.notifications()).data,
  });
}

export function useSetTrading() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (enabled: boolean) => (await (enabled ? tradingApi.enable() : tradingApi.disable())).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["trading"] });
    },
  });
}

export function useTradingEvents() {
  const session = useAuthStore((state) => state.session);
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!session) return;
    const url = websocketUrl();
    if (!url) return;
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let closed = false;

    const connect = () => {
      socket = new WebSocket(url);
      socket.onmessage = () => {
        void queryClient.invalidateQueries({ queryKey: ["trading"] });
      };
      socket.onclose = () => {
        if (!closed) timer = setTimeout(connect, 5000);
      };
    };
    connect();
    return () => {
      closed = true;
      if (timer) clearTimeout(timer);
      socket?.close();
    };
  }, [queryClient, session]);
}
