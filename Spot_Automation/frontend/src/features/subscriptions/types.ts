export interface Installment {
  part?: number;
  installment_number?: number;
  duration_days: number;
  amount: number;
}

export interface SubscriptionPlan {
  plan_id?: string;
  id?: string;
  name: string;
  description?: string;
  price?: number;
  monthly_price?: number;
  currency: string;
  duration_days: number;
  installments?: Installment[];
  network?: string;
  status?: string;
  is_active?: boolean;
}

export interface Subscription {
  subscription_id?: string;
  id?: string;
  plan_id?: string;
  plan_name?: string;
  status?: string;
  subscription_status?: string;
  total_duration_days?: number;
  installments_paid?: number;
  installments_remaining?: number;
  next_payment_amount?: number;
  currency?: string;
  network?: string;
  start_date?: string;
  end_date?: string;
}

export interface Payment {
  payment_id?: string;
  id?: string;
  subscription_id?: string;
  installment_number?: number;
  amount?: number;
  currency?: string;
  network?: string;
  token_contract?: string;
  receiving_address?: string;
  transaction_hash?: string;
  status?: string;
  payment_status?: string;
  block_number?: number;
  created_at?: string;
}

export interface Invoice {
  invoice_id?: string;
  id?: string;
  subscription_id?: string;
  installment_number?: number;
  amount?: number;
  currency?: string;
  invoice_status?: string;
  status?: string;
  due_date?: string;
  paid_at?: string;
}

export interface UpcomingPayment {
  installment_number?: number;
  amount?: number;
  currency?: string;
  due_date?: string;
  [key: string]: unknown;
}

export function planId(plan: SubscriptionPlan): string {
  return plan.plan_id ?? plan.id ?? "";
}

export function subscriptionId(subscription: Subscription): string {
  return subscription.subscription_id ?? subscription.id ?? "";
}

export function paymentId(payment: Payment): string {
  return payment.payment_id ?? payment.id ?? "";
}

export function subscriptionStatus(subscription: Subscription): string {
  return subscription.status ?? subscription.subscription_status ?? "UNKNOWN";
}
