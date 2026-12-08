import { apiFetch } from "@/lib/api";
import type { Invoice, Payment, Subscription, SubscriptionPlan, UpcomingPayment } from "./types";

export const subscriptionsApi = {
  plans: () => apiFetch<SubscriptionPlan[]>("/subscriptions/plans"),
  subscribe: (plan_id: string) => apiFetch<Subscription>("/subscriptions", { method: "POST", body: { plan_id } }),
  me: () => apiFetch<Subscription>("/subscriptions/me"),
  history: (params: { status?: string; page: number; limit: number }) =>
    apiFetch<Subscription[]>("/subscriptions/me/history", { params }),
  cancel: (id: string) => apiFetch<Subscription>(`/subscriptions/${id}/cancel`, { method: "POST" }),
  createPayment: (body: { subscription_id: string; installment_number: number }) =>
    apiFetch<Payment>("/subscriptions/payments", { method: "POST", body }),
  verifyPayment: (id: string, transaction_hash: string) =>
    apiFetch<Payment>(`/subscriptions/payments/${id}/verify`, { method: "POST", body: { transaction_hash } }),
  payments: (params: { status?: string; subscription_id?: string; page: number; limit: number }) =>
    apiFetch<Payment[]>("/subscriptions/payments", { params }),
  invoices: (params: { status?: string; subscription_id?: string; page: number; limit: number }) =>
    apiFetch<Invoice[]>("/subscriptions/billing/invoices", { params }),
  upcoming: () => apiFetch<UpcomingPayment[]>("/subscriptions/billing/upcoming"),
  overdue: (params: { page: number; limit: number }) =>
    apiFetch<Invoice[]>("/subscriptions/billing/overdue", { params }),
};
