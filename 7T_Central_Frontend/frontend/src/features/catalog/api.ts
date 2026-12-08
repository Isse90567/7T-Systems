import { apiFetch } from "@/lib/api";

export interface Installment {
  installment_number: number;
  amount: string;
  duration_days: number;
}

export interface ProductPlan {
  plan_id: string;
  name: string;
  currency: string;
  monthly_price: string;
  duration_days: number;
  is_active?: boolean;
  installments?: Installment[];
}

export interface Product {
  id: string;
  slug: string;
  name: string;
  description: string | null;
  logo_url: string | null;
  status: string;
  plans: ProductPlan[];
  metadata_json?: Record<string, unknown>;
}

export const catalogApi = {
  list: () => apiFetch<Product[]>("/products"),
  get: (idOrSlug: string) => apiFetch<Product>(`/products/${idOrSlug}`),
  bySlug: (slug: string) => apiFetch<Product>(`/products/slug/${slug}`),
};
