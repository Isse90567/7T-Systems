export type ExecutionStatus =
  | "PENDING"
  | "AWAITING_APPROVAL"
  | "AWAITING_SIGNATURE"
  | "PROCESSING"
  | "SUCCESS"
  | "FAILED"
  | "EXPIRED";

export type Decision = "QUALIFIED" | "REJECTED" | "PENDING";

export interface Attempt {
  id: string;
  attempt_number: number;
  transaction_signature?: string | null;
  status: string;
  error_message?: string | null;
  created_at: string;
  broadcasted_at?: string | null;
  confirmed_at?: string | null;
}

export interface Verification {
  id: string;
  execution_id: string;
  transaction_signature: string;
  verification_status: string;
  actual_sol_spent?: number | string | null;
  actual_token_received?: number | string | null;
  transaction_fee?: number | string | null;
  block_slot?: number | null;
  block_time?: string | null;
  verified_at?: string | null;
}

export interface Execution {
  id: string;
  user_id: string;
  token_address: string;
  token_symbol: string;
  token_name: string;
  wallet_address: string;
  chain_id: string;
  buy_amount_sol: number | string;
  actual_sol_spent?: number | string | null;
  actual_token_received?: number | string | null;
  execution_price?: number | string | null;
  slippage?: number | string | null;
  status: ExecutionStatus;
  failure_reason?: string | null;
  discovery_event_id: string;
  evaluation_id?: string | null;
  quote_id?: string | null;
  expected_token_amount?: number | string | null;
  price_impact_percent?: number | string | null;
  approval_expires_at?: string | null;
  created_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  attempts: Attempt[];
  verification?: Verification | null;
}

export interface Wallet {
  id?: string | null;
  user_id: string;
  wallet_address?: string | null;
  wallet_network: string;
  wallet_status: string;
  auto_trading_enabled: boolean;
  connected_at?: string | null;
  disconnected_at?: string | null;
  challenge?: { message: string; token: string } | null;
}

export interface TradingConfig {
  buy_amount_sol: number | string;
  max_slippage_percent: number | string;
  max_price_impact_percent: number | string;
  rule_version: string;
  chain_id: string;
  managed_by: string;
}

export interface TradingStatus {
  bot_status: "ACTIVE" | "INACTIVE";
  auto_trading_enabled: boolean;
  wallet?: Wallet | null;
  readiness: { ready: boolean; reasons: string[] };
  config: TradingConfig;
  summary: { total: number; successful: number; failed: number; pending: number; tokens_purchased: number };
  live_trading_enabled: boolean;
  web3_configured: boolean;
}

export interface DiscoveryFinding {
  rule_code: string;
  category: string;
  result: "PASS" | "FAIL" | "WARNING" | "UNKNOWN";
  severity: string;
  observed_value?: unknown;
  expected_value?: unknown;
  reason: string;
}

export interface Discovery {
  id: string;
  chain_id: string;
  token_address: string;
  token_symbol: string;
  token_name: string;
  rule_version: string;
  discovery_event_id: string;
  decision: Decision;
  evaluated_at: string;
  expires_at: string;
  summary: string;
  findings: DiscoveryFinding[];
}

export interface Balance {
  wallet_address: string;
  lamports: number;
  sol: number | string;
}

export interface DashboardData {
  status: TradingStatus;
  recent_executions: Execution[];
  total_executions: number;
}

export interface NotificationItem {
  id: string;
  execution_id: string;
  title: string;
  message: string;
  level: "info" | "warning" | "success" | "error";
  created_at: string;
  read: boolean;
}

export interface ApprovalResult {
  execution: Execution;
  unsigned_transaction?: string | null;
  approval_token?: string | null;
  transaction_signature?: string | null;
  message: string;
}
