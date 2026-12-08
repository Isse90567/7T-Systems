export interface ExchangeProvider {
  provider_id: string;
  name: string;
  status?: string;
  [key: string]: unknown;
}

export interface ExchangeAccount {
  account_id: string;
  provider_id: string;
  account_name: string;
  connection_status?: string;
  created_at?: string;
  [key: string]: unknown;
}

export interface CredentialStatus {
  credential_status?: string;
  has_credentials?: boolean;
  last_validated_at?: string | null;
  [key: string]: unknown;
}

export interface ConnectionStatus {
  connection_status?: string;
  [key: string]: unknown;
}

export interface ConnectionTestResult {
  account_id?: string;
  connection_status?: string;
  api_permissions_valid?: boolean;
  tested_at?: string;
  [key: string]: unknown;
}

export interface ConnectionHealth {
  status?: string;
  health_status?: string;
  last_checked_at?: string;
  [key: string]: unknown;
}
