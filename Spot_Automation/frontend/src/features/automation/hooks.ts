"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { automationApi } from "./api";

export const automationKeys = {
  all: ["automation"] as const,
  status: ["automation", "status"] as const,
  cycles: (page: number, limit: number) => ["automation", "cycles", page, limit] as const,
  cycle: (id: string) => ["automation", "cycles", "detail", id] as const,
  monitoring: ["automation", "monitoring"] as const,
};

export function useAutomationStatus() {
  return useQuery({
    queryKey: automationKeys.status,
    queryFn: async () => (await automationApi.status()).data,
    refetchInterval: 15_000,
  });
}

export function useAutomationMonitoring() {
  return useQuery({
    queryKey: automationKeys.monitoring,
    queryFn: async () => (await automationApi.monitoring()).data,
    refetchInterval: 15_000,
  });
}

export function useAutomationCycles(page: number, limit = 20) {
  return useQuery({
    queryKey: automationKeys.cycles(page, limit),
    queryFn: async () => automationApi.cycles({ page, limit }),
    refetchInterval: 30_000,
    placeholderData: (previous) => previous,
  });
}

export function useAutomationCycle(id: string | null) {
  return useQuery({
    queryKey: automationKeys.cycle(id ?? "none"),
    queryFn: async () => (await automationApi.cycle(id as string)).data,
    enabled: Boolean(id),
  });
}

function useAutomationAction(action: () => ReturnType<typeof automationApi.start>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: action,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: automationKeys.all });
    },
  });
}

export function useStartAutomation() {
  return useAutomationAction(automationApi.start);
}

export function useStopAutomation() {
  return useAutomationAction(automationApi.stop);
}
