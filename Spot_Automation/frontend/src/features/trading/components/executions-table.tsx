import { StatusBadge } from "@/components/status-badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import type { TradeExecution } from "../types";

export function ExecutionsTable({
  executions,
  onSelect,
}: {
  executions: TradeExecution[];
  onSelect: (execution: TradeExecution) => void;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Executed</TableHead>
          <TableHead>Symbol</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Requested</TableHead>
          <TableHead>Filled</TableHead>
          <TableHead>Avg price</TableHead>
          <TableHead>Order ID</TableHead>
          <TableHead>Error</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {executions.map((execution) => (
          <TableRow
            key={execution.id}
            role="button"
            tabIndex={0}
            className="cursor-pointer"
            onClick={() => onSelect(execution)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") onSelect(execution);
            }}
          >
            <TableCell className="whitespace-nowrap text-muted-foreground">
              {formatDate(execution.executed_at)}
            </TableCell>
            <TableCell className="font-medium">{execution.symbol}</TableCell>
            <TableCell>
              <StatusBadge value={execution.execution_status} />
            </TableCell>
            <TableCell>{formatNumber(execution.requested_quantity, 6)}</TableCell>
            <TableCell>{formatNumber(execution.filled_quantity, 6)}</TableCell>
            <TableCell>{formatNumber(execution.average_entry_price)}</TableCell>
            <TableCell className="font-mono text-xs">{execution.binance_order_id ?? "—"}</TableCell>
            <TableCell className="max-w-xs truncate text-muted-foreground">{execution.error_details ?? "—"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
