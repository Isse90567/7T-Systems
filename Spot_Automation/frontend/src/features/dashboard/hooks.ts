"use client";

import { useQuery } from "@tanstack/react-query";
import { readCount } from "@/lib/format";
import { dashboardApi } from "./api";

export function useDashboardSummary() {
  return useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: async () => (await dashboardApi.summary()).data,
    refetchInterval: 30_000,
    select: (data) => ({
      decisions: readCount(data, ["total_decisions", "decisions", "totalDecisions"]),
      executions: readCount(data, ["total_executions", "executions", "totalExecutions"]),
      openPositions: readCount(data, ["open_positions", "positions", "openPositions"]),
      raw: data,
    }),
  });
}
