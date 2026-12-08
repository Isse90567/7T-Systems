export type Role = "TRADER" | "ADMIN";

export interface AuthorizationInfo {
  user_id: string;
  role: Role;
  permissions?: string[];
}

export interface TradingEligibility {
  eligible: boolean;
  reason?: string | null;
  checks?: {
    role?: string;
    subscription?: string;
    exchange_connection?: string;
    available_usdt_balance?: number;
    minimum_required_balance?: number;
    [key: string]: unknown;
  };
}
