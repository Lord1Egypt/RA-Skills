import { NextResponse } from "next/server";
import { serverClient, authorized } from "@/lib/supabase";

const TAG_FIELDS = ["brand", "purpose", "status", "client", "status_since", "next_action", "rest_until"];

// POST a JSON array of health rows (connectors/schema.json) with Authorization: Bearer ADMIN_TOKEN.
// Writes health_snapshots only. It never updates the domains table, so a sync cannot change a tag.
// Feed it from scripts/dns_check.py --json, a connector --json, or the optional MCP source.
export async function POST(req: Request) {
  if (!(await authorized(req))) return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  const body = await req.json();
  const rows: Record<string, unknown>[] = Array.isArray(body) ? body : [body];
  const bad = rows.filter((r) => TAG_FIELDS.some((f) => f in r));
  if (bad.length) return NextResponse.json({ error: "health rows must not carry tag fields", count: bad.length }, { status: 400 });
  const snapshots = rows.map((r) => ({
    domain: String(r.domain).toLowerCase(), source: r.source, checked_at: r.checked_at,
    inboxes: r.inboxes ?? null, sent_7d: r.sent_7d ?? null, bounce_rate_7d: r.bounce_rate_7d ?? null,
    spam_rate_7d: r.spam_rate_7d ?? null, warmup_score: r.warmup_score ?? null,
    blocklists: r.blocklists ?? [], dns: r.dns ?? {}, errors: r.errors ?? [],
  }));
  const { error } = await serverClient().from("health_snapshots").insert(snapshots);
  if (error) return NextResponse.json({ error: error.message }, { status: 500 });
  return NextResponse.json({ inserted: snapshots.length });
}
