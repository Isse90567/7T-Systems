export interface AdminUser {
  user_id: string;
  full_name?: string | null;
  email?: string;
  account_status?: string;
  role?: string;
  created_at?: string;
  [key: string]: unknown;
}

export interface UserAccess {
  user_id: string;
  role?: string;
  permissions?: string[];
  account_status?: string;
  [key: string]: unknown;
}

export interface PlatformMonitoring {
  automation_instances: number;
  running_automations: number;
  cycles: number;
  running_cycles: number;
  failed_cycles: number;
  cancelled_cycles: number;
  completed_with_errors_cycles: number;
  decisions: number;
  executions: number;
  open_positions: number;
  notifications: number;
}
