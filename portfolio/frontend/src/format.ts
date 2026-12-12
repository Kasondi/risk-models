const monthYear = new Intl.DateTimeFormat("en", { month: "short", year: "numeric" });

export function formatMonth(value: string | null | undefined): string {
  return value ? monthYear.format(new Date(value)) : "";
}

export function formatRange(start: string | null, end: string | null): string {
  if (!start && !end) return "";
  const s = formatMonth(start);
  if (start && !end && new Date(start).getTime() > Date.now()) return `From ${s}`;
  const e = end ? formatMonth(end) : "Present";
  return s ? `${s} – ${e}` : e;
}

export function timeAgo(value: string | null): string {
  if (!value) return "";
  const days = Math.floor((Date.now() - new Date(value).getTime()) / 86_400_000);
  if (days < 1) return "today";
  if (days < 30) return `${days}d ago`;
  if (days < 365) return `${Math.floor(days / 30)}mo ago`;
  return `${Math.floor(days / 365)}y ago`;
}
