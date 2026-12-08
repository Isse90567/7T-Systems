"use client";

import { useQuery } from "@tanstack/react-query";
import { tradingApi } from "./api";
import type { DecisionFilters, ExecutionFilters } from "./types";

export const tradingKeys = {
  dashboard: ["trading", "dashboard"] as const,
  pairs: ["trading", "pairs"] as const,
  decisions: (filters: DecisionFilters) => ["trading", "decisions", filters] as const,
  decision: (id: string) => ["trading", "decisions", "detail", id] as const,
  executions: (filters: ExecutionFilters) => ["trading", "executions", filters] as const,
  execution: (id: string) => ["trading", "executions", "detail", id] as const,
};

export function useTradingDashboard() {
  return useQuery({
    queryKey: tradingKeys.dashboard,
    queryFn: async () => (await tradingApi.dashboard()).data,
    refetchInterval: 30_000,
  });
}

export function useTradingPairs() {
  return useQuery({
    queryKey: tradingKeys.pairs,
    queryFn: async () => (await tradingApi.pairs()).data,
    staleTime: 300_000,
  });
}

export function useDecisions(filters: DecisionFilters) {
  return useQuery({
    queryKey: tradingKeys.decisions(filters),
    queryFn: async () => tradingApi.decisions(filters),
    refetchInterval: 15_000,
    placeholderData: (previous) => previous,
  });
}

export function useDecision(id: string | null) {
  return useQuery({
    queryKey: tradingKeys.decision(id ?? "none"),
    queryFn: async () => (await tradingApi.decision(id as string)).data,
    enabled: Boolean(id),
  });
}

export function useExecutions(filters: ExecutionFilters) {
  return useQuery({
    queryKey: tradingKeys.executions(filters),
    queryFn: async () => tradingApi.executions(filters),
    refetchInterval: 20_000,
    placeholderData: (previous) => previous,
  });
}

export function useExecution(id: string | null) {
  return useQuery({
    queryKey: tradingKeys.execution(id ?? "none"),
    queryFn: async () => (await tradingApi.execution(id as string)).data,
    enabled: Boolean(id),
  });
}
