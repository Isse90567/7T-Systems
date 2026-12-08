import { Badge, type BadgeProps } from "@/components/ui/badge";

type Tone = NonNullable<BadgeProps["variant"]>;

const RULES: Array<{ pattern: RegExp; tone: Tone }> = [
  { pattern: /^(BUY|ACTIVE|CONNECTED|VALID|COMPLETED|CONFIRMED|RUNNING|HEALTHY|READ|PAID|SUCCESS|QUALIFIED)$/, tone: "success" },
  { pattern: /^(NO_TRADE|FAILED|ERROR|OVERDUE|EXPIRED|SUSPENDED|DELETED|CANCELLED|INVALID|UNHEALTHY|REJECTED)$/, tone: "danger" },
  { pattern: /^(PENDING|PENDING_PAYMENT|PENDING_VERIFICATION|SKIPPED|WARNING|DEGRADED|UNREAD|AWAITING_APPROVAL|AWAITING_SIGNATURE|PROCESSING)$/, tone: "warning" },
];

export function StatusBadge({ value }: { value?: string | null }) {
  const normalized = value ?? "UNKNOWN";
  const tone = RULES.find((rule) => rule.pattern.test(normalized))?.tone ?? "neutral";
  return <Badge variant={tone}>{normalized.replaceAll("_", " ")}</Badge>;
}
