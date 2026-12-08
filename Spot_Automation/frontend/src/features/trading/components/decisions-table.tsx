import { StatusBadge } from "@/components/status-badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate, formatNumber } from "@/lib/format";
import type { TradingDecision } from "../types";

export function DecisionsTable({
  decisions,
  onSelect,
}: {
  decisions: TradingDecision[];
  onSelect: (decision: TradingDecision) => void;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Decision time</TableHead>
          <TableHead>Symbol</TableHead>
          <TableHead>Decision</TableHead>
          <TableHead>Entry</TableHead>
          <TableHead>Stop loss</TableHead>
          <TableHead>Take profit</TableHead>
          <TableHead>R/R</TableHead>
          <TableHead>Reason</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {decisions.map((decision) => (
          <TableRow
            key={decision.id}
            role="button"
            tabIndex={0}
            className="cursor-pointer"
            onClick={() => onSelect(decision)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") onSelect(decision);
            }}
          >
            <TableCell className="whitespace-nowrap text-muted-foreground">{formatDate(decision.decision_timestamp)}</TableCell>
            <TableCell className="font-medium">{decision.symbol}</TableCell>
            <TableCell>
              <StatusBadge value={decision.decision_type} />
            </TableCell>
            <TableCell>{formatNumber(decision.entry_price)}</TableCell>
            <TableCell>{formatNumber(decision.stop_loss)}</TableCell>
            <TableCell>{formatNumber(decision.take_profit)}</TableCell>
            <TableCell>{formatNumber(decision.risk_reward)}</TableCell>
            <TableCell className="max-w-xs truncate text-muted-foreground">{decision.rejection_reason ?? "—"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
