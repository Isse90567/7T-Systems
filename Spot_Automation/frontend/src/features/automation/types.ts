export interface AutomationCycle {
  id: string;
  cycle_number?: number;
  cycle_status: string;
  scheduled_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  error_details?: string | null;
}

export interface AutomationStatus {
  id?: string;
  automation_id?: string;
  automation_status?: string;
  status?: string;
  started_at?: string | null;
  stopped_at?: string | null;
  last_cycle_at?: string | null;
  next_cycle_at?: string | null;
  current_cycle?: AutomationCycle | null;
  current_cycle_status: string | null;
}

export interface AutomationMonitoring {
  automation_status?: string;
  current_cycle?: AutomationCycle | null;
  last_completed_cycle?: AutomationCycle | null;
  next_scheduled_cycle: string | null;
  failed_cycles?: number;
  skipped_cycles?: number;
  completed_cycles?: number;
  health?: string;
  [key: string]: unknown;
}

export function statusOf(status?: AutomationStatus | null): string {
  return status?.automation_status ?? status?.status ?? "STOPPED";
}
