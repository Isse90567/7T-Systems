import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import type { NotificationFilters } from "../types";

export function NotificationFiltersBar({
  filters,
  onChange,
}: {
  filters: NotificationFilters;
  onChange: (patch: Partial<NotificationFilters>) => void;
}) {
  return (
    <Card className="mb-4 grid gap-3 p-4 sm:grid-cols-3 lg:grid-cols-5">
      <Select
        aria-label="Notification type"
        value={filters.type ?? ""}
        onChange={(event) => onChange({ type: event.target.value as NotificationFilters["type"], page: 1 })}
      >
        <option value="">All types</option>
        {["TRADING", "AUTOMATION", "EXCHANGE", "SUBSCRIPTION", "SYSTEM", "SECURITY"].map((type) => (
          <option key={type} value={type}>
            {type}
          </option>
        ))}
      </Select>
      <Select
        aria-label="Priority"
        value={filters.priority ?? ""}
        onChange={(event) => onChange({ priority: event.target.value as NotificationFilters["priority"], page: 1 })}
      >
        <option value="">All priorities</option>
        {["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((priority) => (
          <option key={priority} value={priority}>
            {priority}
          </option>
        ))}
      </Select>
      <Select
        aria-label="Read status"
        value={filters.read_status ?? ""}
        onChange={(event) => onChange({ read_status: event.target.value as NotificationFilters["read_status"], page: 1 })}
      >
        <option value="">All read states</option>
        <option value="UNREAD">Unread</option>
        <option value="READ">Read</option>
      </Select>
      <Input
        type="number"
        min={1}
        aria-label="Page size"
        value={filters.limit}
        onChange={(event) => onChange({ limit: Number(event.target.value) || 20, page: 1 })}
      />
      <button
        type="button"
        className="rounded-md border border-border px-3 text-sm text-muted-foreground transition-colors hover:bg-muted"
        onClick={() => onChange({ type: "", priority: "", read_status: "", page: 1 })}
      >
        Clear filters
      </button>
    </Card>
  );
}
