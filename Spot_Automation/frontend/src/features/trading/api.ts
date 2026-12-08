import { apiFetch } from "@/lib/api";
import type { DecisionFilters, ExecutionFilters, TradeExecution, TradingDashboard, TradingDecision, TradingPair } from "./types";

export const tradingApi = {
  dashboard: () => apiFetch<TradingDashboard>("/trading/dashboard"),
  pairs: () => apiFetch<TradingPair[]>("/trading/pairs"),
  decisions: (filters: DecisionFilters) => apiFetch<TradingDecision[]>("/trading/decisions", { params: { ...filters } }),
  decision: (id: string) => apiFetch<TradingDecision>(`/trading/decisions/${id}`),
  executions: (filters: ExecutionFilters) => apiFetch<TradeExecution[]>("/trading/executions", { params: { ...filters } }),
  execution: (id: string) => apiFetch<TradeExecution>(`/trading/executions/${id}`),
};
