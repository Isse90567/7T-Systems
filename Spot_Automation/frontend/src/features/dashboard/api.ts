import { apiFetch } from "@/lib/api";
import type { TradingDashboard } from "@/features/trading/types";

export const dashboardApi = {
  summary: () => apiFetch<TradingDashboard>("/trading/dashboard"),
};
