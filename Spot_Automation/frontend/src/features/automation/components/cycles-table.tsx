import { StatusBadge } from "@/components/status-badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate } from "@/lib/format";
import type { AutomationCycle } from "../types";

export function CyclesTable({
  cycles,
  onSelect,
}: {
  cycles: AutomationCycle[];
  onSelect: (cycle: AutomationCycle) => void;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Cycle</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Scheduled</TableHead>
          <TableHead>Started</TableHead>
          <TableHead>Completed</TableHead>
          <TableHead>Error</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {cycles.map((cycle) => (
          <TableRow
            key={cycle.id}
            role="button"
            tabIndex={0}
            className="cursor-pointer"
            onClick={() => onSelect(cycle)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") onSelect(cycle);
            }}
          >
            <TableCell className="font-medium">#{cycle.cycle_number ?? "—"}</TableCell>
            <TableCell>
              <StatusBadge value={cycle.cycle_status} />
            </TableCell>
            <TableCell className="text-muted-foreground">{formatDate(cycle.scheduled_at)}</TableCell>
            <TableCell className="text-muted-foreground">{formatDate(cycle.started_at)}</TableCell>
            <TableCell className="text-muted-foreground">{formatDate(cycle.completed_at)}</TableCell>
            <TableCell className="max-w-xs truncate text-muted-foreground">{cycle.error_details ?? "—"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
