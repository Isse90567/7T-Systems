import { apiFetch } from "@/lib/api";
import type { AutomationCycle, AutomationMonitoring, AutomationStatus } from "./types";

export const automationApi = {
  start: () => apiFetch<AutomationStatus>("/automation/start", { method: "POST" }),
  stop: () => apiFetch<AutomationStatus>("/automation/stop", { method: "POST" }),
  status: () => apiFetch<AutomationStatus>("/automation/status"),
  cycles: (params: { page: number; limit: number }) => apiFetch<AutomationCycle[]>("/automation/cycles", { params }),
  cycle: (id: string) => apiFetch<AutomationCycle>(`/automation/cycles/${id}`),
  monitoring: () => apiFetch<AutomationMonitoring>("/automation/monitoring"),
};
