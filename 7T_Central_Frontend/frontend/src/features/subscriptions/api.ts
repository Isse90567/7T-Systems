import { apiFetch } from "@/lib/api";

export interface Subscription {
  id: string;
  user_id: string;
  product_id: string;
  plan_id: string;
  plan_snapshot: {
    plan_id?: string;
    name?: string;
    monthly_price?: string;
    currency?: string;
    duration_days?: number;
    installments?: { installment_number: number; amount: string; duration_days: number }[];
  };
  status: string;
  current_installment: number;
  installments_paid: number;
  start_date: string | null;
  end_date: string | null;
  cancelled_at: string | null;
  latest_payment_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Payment {
  id: string;
  user_id: string;
  product_id: string;
  subscription_id: string | null;
  provider: string;
  provider_ref: string | null;
  amount: string;
  currency: string;
  status: string;
  kind: string;
  installment_number: number | null;
  verification: Record<string, unknown>;
  confirmed_at: string | null;
  created_at: string;
}

export interface PaymentInstructions {
  provider: string;
  amount: string;
  currency: string;
  to_address: string | null;
  token_contract: string | null;
}

export interface InitiatePaymentResult {
  payment: Payment;
  instructions: PaymentInstructions;
}

export interface VerifyPaymentResult {
  payment: Payment;
  verification: Record<string, unknown>;
}

export interface Entitlement {
  product_slug: string;
  product_id: string;
  active: boolean;
  subscription_status: string;
  subscription_id: string | null;
  end_date: string | null;
}

export const subscriptionsApi = {
  list: () => apiFetch<Subscription[]>("/subscriptions"),
  create: (body: { product_id: string; plan_id: string }) =>
    apiFetch<Subscription>("/subscriptions", { method: "POST", body }),
  byProduct: (productId: string) => apiFetch<Subscription | null>(`/subscriptions/product/${productId}`),
};

export const paymentsApi = {
  list: () => apiFetch<Payment[]>("/payments"),
  initiate: (body: { product_id: string; plan_id: string; installment_number?: number }) =>
    apiFetch<InitiatePaymentResult>("/payments", { method: "POST", body: { ...body, provider: "BSC_USDT" } }),
  verify: (id: string, txHash: string) =>
    apiFetch<VerifyPaymentResult>(`/payments/${id}/verify`, { method: "POST", body: { tx_hash: txHash } }),
  entitlement: (slug: string) => apiFetch<Entitlement>(`/entitlements/${slug}`),
};
