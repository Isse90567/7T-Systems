import { apiFetch } from "@/lib/api";
import type {
  ConnectionHealth,
  ConnectionStatus,
  ConnectionTestResult,
  CredentialStatus,
  ExchangeAccount,
  ExchangeProvider,
} from "./types";

export const exchangesApi = {
  providers: () => apiFetch<ExchangeProvider[]>("/exchanges/providers"),
  createAccount: (body: { provider_id: string; account_name: string }) =>
    apiFetch<ExchangeAccount>("/exchanges/accounts", { method: "POST", body }),
  accounts: (params: { page: number; limit: number }) => apiFetch<ExchangeAccount[]>("/exchanges/accounts", { params }),
  updateAccount: (id: string, body: { account_name: string }) =>
    apiFetch<ExchangeAccount>(`/exchanges/accounts/${id}`, { method: "PATCH", body }),
  deleteAccount: (id: string) => apiFetch<unknown>(`/exchanges/accounts/${id}`, { method: "DELETE" }),
  saveCredentials: (id: string, body: { api_key: string; api_secret: string }) =>
    apiFetch<CredentialStatus>(`/exchanges/accounts/${id}/credentials`, { method: "POST", body }),
  credentialStatus: (id: string) => apiFetch<CredentialStatus>(`/exchanges/accounts/${id}/credentials/status`),
  deleteCredentials: (id: string) =>
    apiFetch<unknown>(`/exchanges/accounts/${id}/credentials`, { method: "DELETE" }),
  testConnection: (id: string) =>
    apiFetch<ConnectionTestResult>(`/exchanges/accounts/${id}/connection/test`, { method: "POST" }),
  connectionStatus: (id: string) => apiFetch<ConnectionStatus>(`/exchanges/accounts/${id}/connection/status`),
  connectionHealth: (id: string) => apiFetch<ConnectionHealth>(`/exchanges/accounts/${id}/connection/health`),
};
