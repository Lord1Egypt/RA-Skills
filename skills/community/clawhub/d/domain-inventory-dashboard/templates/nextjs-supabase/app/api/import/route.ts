import { NextResponse } from "next/server";
import { serverClient, authorized } from "@/lib/supabase";
import { parseCsv } from "@/lib/csv";
import { checkRows } from "@/lib/import-check";

// POST a CSV body (columns as in sample-data/domains.csv). Authorization: Bearer ADMIN_TOKEN,
// or a signed in team member. Without ?commit=1 it writes nothing and returns a preview:
// how many rows would be written and every row error. With ?commit=1 it writes the valid
// rows only. Brands are matched on client plus brand name. Health columns in the CSV
// (spam_rate_7d, blocklists) are ignored: health comes from syncs.
export async function POST(req: Request) {
  if (!(await authorized(req))) return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  const checked = checkRows(parseCsv(await req.text()));
  const valid = checked.filter((c) => c.errors.length === 0);
  const rowErrors = checked.filter((c) => c.errors.length).map((c) => ({ line: c.line, domain: c.row.domain, errors: c.errors }));
  const commit = new URL(req.url).searchParams.get("commit") === "1";
  if (!commit) {
    return NextResponse.json({ preview: true, received: checked.length, would_write: valid.length, row_errors: rowErrors,
      next: "Fix the row errors or accept them, then POST again with ?commit=1" });
  }

  const db = serverClient();
  const errors: string[] = [];
  const clientIds = new Map<string, string>();
  for (const name of new Set(valid.map((c) => c.row.client).filter(Boolean))) {
    const { data, error } = await db.from("clients").upsert({ name }, { onConflict: "name" }).select("id").single();
    if (error) errors.push(`client ${name}: ${error.message}`); else clientIds.set(name, data.id);
  }
  const brandIds = new Map<string, string>();
  for (const { row: r } of valid) {
    const key = `${r.client ?? ""}|${r.brand}`;
    if (brandIds.has(key)) continue;
    const clientId = r.client ? clientIds.get(r.client) ?? null : null;
    let q = db.from("brands").select("id").eq("name", r.brand);
    q = clientId ? q.eq("client_id", clientId) : q.is("client_id", null);
    const { data: found } = await q.maybeSingle();
    if (found) { brandIds.set(key, found.id); continue; }
    const { data, error } = await db.from("brands").insert({ name: r.brand, client_id: clientId }).select("id").single();
    if (error) errors.push(`brand ${r.brand}: ${error.message}`); else brandIds.set(key, data.id);
  }

  const domains = valid.map(({ row: r }) => ({
    domain: r.domain, brand_id: brandIds.get(`${r.client ?? ""}|${r.brand}`), purpose: r.purpose,
    status: r.status, status_since: r.status_since || null, provider: r.provider || null,
    inboxes: r.inboxes ? Number(r.inboxes) : null, registrar: r.registrar || null,
    registrar_account: r.registrar_account || null, registered_on: r.registered_on || null,
    renews_on: r.renews_on || null, auto_renew: r.auto_renew ? r.auto_renew === "true" : null,
    yearly_cost: r.yearly_cost ? Number(r.yearly_cost) : null, rest_until: r.rest_until || null,
    next_action: r.next_action || null, notes: r.notes || null,
  }));
  const { error } = domains.length ? await db.from("domains").upsert(domains, { onConflict: "domain" }) : { error: null };
  if (error) errors.push(error.message);
  return NextResponse.json({ preview: false, received: checked.length, upserted: error ? 0 : domains.length, row_errors: rowErrors, errors },
    { status: errors.length || rowErrors.length ? 207 : 200 });
}
