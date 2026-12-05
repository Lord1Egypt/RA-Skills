// Checks every CSV row before the import route writes anything.
export const PURPOSES = new Set(["cold_outbound", "warmup_only", "newsletter", "brand_redirect"]);
export const STATUSES = new Set(["active", "resting", "set_aside", "retired"]);
const DATE = /^\d{4}-\d{2}-\d{2}$/;

export type Row = Record<string, string>;
export interface Checked { line: number; row: Row; errors: string[] }

// Checks every row before anything is written. A domain listed twice keeps its first row
// and the repeat is reported. Exported so it can be tested without a database.
export function checkRows(rows: Row[]): Checked[] {
  const seen = new Map<string, number>();
  return rows.map((r, i) => {
    const line = i + 2;
    const errors: string[] = [];
    const domain = (r.domain ?? "").trim().toLowerCase();
    if (!domain) errors.push("no domain");
    else if (seen.has(domain)) errors.push(`duplicate of line ${seen.get(domain)}`);
    else seen.set(domain, line);
    if (!r.brand) errors.push("no brand");
    if (!PURPOSES.has(r.purpose)) errors.push(`purpose "${r.purpose ?? ""}" not allowed`);
    if (!STATUSES.has(r.status)) errors.push(`status "${r.status ?? ""}" not allowed`);
    if (r.status === "resting" && !r.rest_until) errors.push("resting needs rest_until");
    for (const f of ["status_since", "registered_on", "renews_on", "rest_until"]) {
      if (r[f] && !DATE.test(r[f])) errors.push(`${f} must be YYYY-MM-DD`);
    }
    for (const f of ["inboxes", "yearly_cost"]) {
      if (r[f] && Number.isNaN(Number(r[f]))) errors.push(`${f} must be a number`);
    }
    if (r.auto_renew && !["true", "false"].includes(r.auto_renew)) errors.push("auto_renew must be true or false");
    return { line, row: { ...r, domain }, errors };
  });
}
