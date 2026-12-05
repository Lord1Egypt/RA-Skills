export type Purpose = "cold_outbound" | "warmup_only" | "newsletter" | "brand_redirect";
export type Status = "active" | "resting" | "set_aside" | "retired";

export interface DomainRow {
  domain: string;
  client: string | null;
  brand: string;
  brand_color: string | null;
  purpose: Purpose;
  status: Status;
  status_since: string | null;
  provider: string | null;
  inboxes: number | null;
  spam_rate_7d: number | null;
  blocklists: string[];
  renews_on: string | null;
  rest_until: string | null;
  next_action: string | null;
}

export const PURPOSES: Record<Purpose, string> = {
  cold_outbound: "Cold outbound", warmup_only: "Warmup only", newsletter: "Newsletter", brand_redirect: "Brand / redirect",
};
export const STATUSES: Record<Status, string> = {
  active: "Active", resting: "Resting", set_aside: "Set aside", retired: "Retired",
};
