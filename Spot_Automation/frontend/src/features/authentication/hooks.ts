"use client";

import { useQuery } from "@tanstack/react-query";
import { authorizationApi } from "./api";

export function useAuthorization(userId?: string) {
  return useQuery({
    queryKey: ["authorization", "me", userId ?? "anonymous"],
    queryFn: async () => (await authorizationApi.me()).data,
    enabled: Boolean(userId),
    staleTime: 60_000,
  });
}

export function useTradingEligibility(enabled = true) {
  return useQuery({
    queryKey: ["authorization", "me", "trading-eligibility"],
    queryFn: async () => (await authorizationApi.eligibility()).data,
    enabled,
    staleTime: 30_000,
  });
}
