import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import type { DecisionFilters, ExecutionFilters } from "../types";

export function TradingFilters({
  mode,
  filters,
  symbols,
  onChange,
}: {
  mode: "decisions" | "executions";
  filters: DecisionFilters | ExecutionFilters;
  symbols: string[];
  onChange: (patch: Partial<DecisionFilters & ExecutionFilters>) => void;
}) {
  const decision = mode === "decisions" ? ((filters as DecisionFilters).decision ?? "") : "";
  const status = mode === "executions" ? ((filters as ExecutionFilters).status ?? "") : "";

  return (
    <Card className="mb-4 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
      <Select value={filters.symbol ?? ""} onChange={(event) => onChange({ symbol: event.target.value })}>
        <option value="">All symbols</option>
        {symbols.map((symbol) => (
          <option key={symbol} value={symbol}>
            {symbol}
          </option>
        ))}
      </Select>
      {mode === "decisions" ? (
        <Select value={decision} onChange={(event) => onChange({ decision: event.target.value as DecisionFilters["decision"] })}>
          <option value="">All decisions</option>
          <option value="BUY">BUY</option>
          <option value="NO_TRADE">NO_TRADE</option>
        </Select>
      ) : (
        <Input
          placeholder="Status (e.g. FILLED)"
          value={status}
          onChange={(event) => onChange({ status: event.target.value })}
        />
      )}
      <Input
        type="date"
        aria-label="Start date"
        value={filters.start_date?.slice(0, 10) ?? ""}
        onChange={(event) =>
          onChange({
            start_date: event.target.value ? new Date(`${event.target.value}T00:00:00.000Z`).toISOString() : "",
          })
        }
      />
      <Input
        type="date"
        aria-label="End date"
        value={filters.end_date?.slice(0, 10) ?? ""}
        onChange={(event) =>
          onChange({
            end_date: event.target.value ? new Date(`${event.target.value}T23:59:59.999Z`).toISOString() : "",
          })
        }
      />
      <button
        type="button"
        className="rounded-md border border-border px-3 text-sm text-muted-foreground transition-colors hover:bg-muted"
        onClick={() => onChange({ symbol: "", decision: "", status: "", start_date: "", end_date: "", page: 1 })}
      >
        Clear filters
      </button>
    </Card>
  );
}
