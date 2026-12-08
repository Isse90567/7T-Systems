"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { paymentsApi, subscriptionsApi } from "./api";

export function useSubscriptions(enabled = true) {
  return useQuery({
    queryKey: ["subscriptions", "me"],
    queryFn: async () => (await subscriptionsApi.list()).data,
    enabled,
  });
}

export function usePayments(enabled = true) {
  return useQuery({
    queryKey: ["payments", "me"],
    queryFn: async () => (await paymentsApi.list()).data,
    enabled,
  });
}

export function useCreateSubscription() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: subscriptionsApi.create,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
    },
  });
}

export function useInitiatePayment() {
  return useMutation({ mutationFn: paymentsApi.initiate });
}

export function useVerifyPayment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, txHash }: { id: string; txHash: string }) => paymentsApi.verify(id, txHash),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["payments"] });
      void queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
      void queryClient.invalidateQueries({ queryKey: ["entitlement"] });
    },
  });
}

export function useEntitlement(slug: string, enabled = true) {
  return useQuery({
    queryKey: ["entitlement", slug],
    queryFn: async () => (await paymentsApi.entitlement(slug)).data,
    enabled,
  });
}
