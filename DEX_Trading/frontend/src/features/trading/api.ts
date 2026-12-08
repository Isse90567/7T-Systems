import { apiFetch, type Pagination } from "@/lib/api";
import type {
  ApprovalResult,
  Balance,
  DashboardData,
  Discovery,
  Execution,
  NotificationItem,
  TradingStatus,
  Wallet,
} from "./types";

export const tradingApi = {
  wallet: (walletAddress?: string) =>
    apiFetch<Wallet>(
      `/trading/wallet${walletAddress ? `?wallet_address=${encodeURIComponent(walletAddress)}` : ""}`,
    ),
  connectWallet: (body: { wallet_address: string; challenge_token: string; signature: string }) =>
    apiFetch<Wallet>("/trading/wallet/connect", { method: "POST", body: JSON.stringify(body) }),
  disconnectWallet: () => apiFetch<Wallet>("/trading/wallet/disconnect", { method: "DELETE" }),
  balance: () => apiFetch<Balance>("/trading/wallet/balance"),
  status: () => apiFetch<TradingStatus>("/trading/status"),
  enable: () => apiFetch<TradingStatus>("/trading/enable", { method: "POST" }),
  disable: () => apiFetch<TradingStatus>("/trading/disable", { method: "POST" }),
  executions: (params: {
    status?: string;
    token?: string;
    page?: number;
    limit?: number;
    start_date?: string;
    end_date?: string;
  } = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "") query.set(key, String(value));
    });
    return apiFetch<Execution[]>(`/trading/executions?${query.toString()}`);
  },
  execution: (id: string) => apiFetch<Execution>(`/trading/executions/${id}`),
  approve: (id: string, body: { approval_token?: string; signed_transaction?: string }) =>
    apiFetch<ApprovalResult>(`/trading/executions/${id}/approve`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  discoveries: (params: { decision?: string; token?: string; page?: number; limit?: number } = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "") query.set(key, String(value));
    });
    return apiFetch<Discovery[]>(`/trading/discoveries?${query.toString()}`);
  },
  dashboard: () => apiFetch<DashboardData>("/trading/dashboard"),
  notifications: () => apiFetch<NotificationItem[]>("/trading/notifications"),
};

export type ExecutionPage = { items: Execution[]; pagination: Pagination | null };
