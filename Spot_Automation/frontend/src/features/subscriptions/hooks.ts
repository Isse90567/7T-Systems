"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { subscriptionsApi } from "./api";

export const subscriptionKeys = {
  all: ["subscriptions"] as const,
  plans: ["subscriptions", "plans"] as const,
  me: ["subscriptions", "me"] as const,
  history: (page: number) => ["subscriptions", "me", "history", page] as const,
  payments: (page: number) => ["subscriptions", "payments", page] as const,
  invoices: (page: number) => ["subscriptions", "invoices", page] as const,
  upcoming: ["subscriptions", "billing", "upcoming"] as const,
  overdue: ["subscriptions", "billing", "overdue"] as const,
};

export function usePlans() {
  return useQuery({
    queryKey: subscriptionKeys.plans,
    queryFn: async () => (await subscriptionsApi.plans()).data,
    staleTime: 300_000,
  });
}

export function useMySubscription() {
  return useQuery({
    queryKey: subscriptionKeys.me,
    queryFn: async () => (await subscriptionsApi.me()).data,
    refetchInterval: 30_000,
    retry: 1,
  });
}

export function useSubscriptionHistory(page: number, limit = 20) {
  return useQuery({
    queryKey: subscriptionKeys.history(page),
    queryFn: async () => subscriptionsApi.history({ page, limit }),
  });
}

export function usePayments(page: number, limit = 20) {
  return useQuery({
    queryKey: subscriptionKeys.payments(page),
    queryFn: async () => subscriptionsApi.payments({ page, limit }),
    refetchInterval: 30_000,
  });
}

export function useInvoices(page: number, limit = 20) {
  return useQuery({
    queryKey: subscriptionKeys.invoices(page),
    queryFn: async () => subscriptionsApi.invoices({ page, limit }),
    refetchInterval: 30_000,
  });
}

export function useUpcomingPayments() {
  return useQuery({
    queryKey: subscriptionKeys.upcoming,
    queryFn: async () => (await subscriptionsApi.upcoming()).data,
  });
}

export function useOverdueInvoices() {
  return useQuery({
    queryKey: subscriptionKeys.overdue,
    queryFn: async () => (await subscriptionsApi.overdue({ page: 1, limit: 20 })).data,
  });
}

function useSubscriptionMutation<TVariables, TData>(mutationFn: (variables: TVariables) => Promise<TData>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: subscriptionKeys.all });
    },
  });
}

export function useSubscribe() {
  return useSubscriptionMutation((plan_id: string) => subscriptionsApi.subscribe(plan_id));
}

export function useCancelSubscription(id: string) {
  return useSubscriptionMutation(() => subscriptionsApi.cancel(id));
}

export function useCreatePayment() {
  return useSubscriptionMutation(subscriptionsApi.createPayment);
}

export function useVerifyPayment(id: string) {
  return useSubscriptionMutation((transaction_hash: string) => subscriptionsApi.verifyPayment(id, transaction_hash));
}
