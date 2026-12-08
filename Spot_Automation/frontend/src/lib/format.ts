export function formatDate(value?: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatNumber(value?: number | string | null, digits = 2): string {
  if (value === undefined || value === null || value === "") return "—";
  const number = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(number)) return String(value);
  return number.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: digits });
}

export function titleCase(value?: string | null): string {
  if (!value) return "—";
  return value
    .toLowerCase()
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function readCount(source: unknown, keys: string[]): number {
  if (typeof source === "number") return source;
  if (Array.isArray(source)) return source.length;
  if (typeof source !== "object" || source === null) return 0;
  const record = source as Record<string, unknown>;
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "number") return value;
    if (Array.isArray(value)) return value.length;
    if (typeof value === "object" && value !== null) {
      const nested = readCount(value, ["count", "total", "value"]);
      if (nested > 0) return nested;
    }
  }
  return 0;
}
