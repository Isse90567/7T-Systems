import { apiFetch } from "@/lib/api";
import type { AuthorizationInfo, TradingEligibility } from "./types";

export const authorizationApi = {
  me: () => apiFetch<AuthorizationInfo>("/authorization/me"),
  eligibility: () => apiFetch<TradingEligibility>("/authorization/me/trading-eligibility"),
};
