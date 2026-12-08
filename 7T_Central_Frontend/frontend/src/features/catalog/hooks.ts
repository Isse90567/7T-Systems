"use client";

import { useQuery } from "@tanstack/react-query";
import { catalogApi } from "./api";

export function useProducts() {
  return useQuery({ queryKey: ["catalog", "products"], queryFn: async () => (await catalogApi.list()).data });
}

export function useProduct(id: string | undefined) {
  return useQuery({
    queryKey: ["catalog", "product", id],
    queryFn: async () => (await catalogApi.get(id as string)).data,
    enabled: Boolean(id),
  });
}

export function useProductBySlug(slug: string | undefined) {
  return useQuery({
    queryKey: ["catalog", "product-slug", slug],
    queryFn: async () => (await catalogApi.bySlug(slug as string)).data,
    enabled: Boolean(slug),
  });
}
