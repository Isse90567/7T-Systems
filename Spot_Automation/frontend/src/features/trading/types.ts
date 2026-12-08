export type DecisionType = "BUY" | "NO_TRADE";

export interface TradingPair {
  id: string;
  symbol: string;
  base_asset?: string;
  quote_asset?: string;
  trading_status?: string;
  created_at?: string;
}

export interface TradingDecision {
  id: string;
  user_id?: string;
  workflow_run_id?: string;
  symbol: string;
  decision_type: DecisionType;
  entry_price?: number | null;
  stop_loss?: number | null;
  take_profit?: number | null;
  risk_reward?: number | null;
  rejection_reason?: string | null;
  decision_timestamp: string;
  created_at?: string;
}

export interface TradeExecution {
  id: string;
  decision_id?: string | null;
  user_id?: string;
  symbol: string;
  execution_status: string;
  requested_quantity?: number | null;
  filled_quantity?: number | null;
  average_entry_price?: number | null;
  actual_execution_price?: number | null;
  binance_order_id?: string | null;
  execution_fee?: number | null;
  executed_at?: string | null;
  error_details?: string | null;
}

export interface OpenPosition {
  id: string;
  symbol: string;
  entry_price?: number | null;
  current_quantity?: number | null;
  stop_loss?: number | null;
  take_profit?: number | null;
  unrealized_pnl?: number | null;
  position_status?: string;
  opened_at?: string;
  closed_at?: string | null;
}

export interface TradingDashboard {
  [key: string]: unknown;
  recent_decisions?: TradingDecision[];
  decisions?: TradingDecision[];
  open_positions?: OpenPosition[];
  positions?: OpenPosition[];
}

export interface DecisionFilters {
  symbol?: string;
  decision?: DecisionType | "";
  start_date?: string;
  end_date?: string;
  page: number;
  limit: number;
}

export interface ExecutionFilters {
  symbol?: string;
  status?: string;
  start_date?: string;
  end_date?: string;
  page: number;
  limit: number;
}
