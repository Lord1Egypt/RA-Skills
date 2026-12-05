"use client";
import { useMemo, useState } from "react";
import { PURPOSES, STATUSES, type DomainRow, type Purpose, type Status } from "@/lib/types";

const STATUS_COLORS: Record<Status, string> = { active: "#16A34A", resting: "#F59E0B", set_aside: "#94A3B8", retired: "#DC2626" };
const PURPOSE_COLORS: Record<Purpose, string> = { cold_outbound: "#8B5CF6", warmup_only: "#A78BFA", newsletter: "#C4B5FD", brand_redirect: "#DDD6FE" };

function short(d: string | null, withYear = false) {
  if (!d) return "";
  return new Date(d + "T00:00:00").toLocaleDateString("en-US", withYear ? { month: "short", year: "numeric" } : { month: "short", day: "numeric" });
}

function Bars({ items, total }: { items: { label: string; n: number; color: string }[]; total: number }) {
  return (
    <>
      {items.map((e) => (
        <div className="bar-row" key={e.label}>
          <span className="lab"><i style={{ background: e.color }} />{e.label}</span>
          <div className="track"><div className="fill" style={{ width: `${total ? (e.n / total) * 100 : 0}%`, background: e.color }} /></div>
          <b>{e.n}</b>
        </div>
      ))}
    </>
  );
}

export default function DomainsTable({ rows }: { rows: DomainRow[] }) {
  const [q, setQ] = useState("");
  const [brand, setBrand] = useState("");
  const [purpose, setPurpose] = useState("");
  const [status, setStatus] = useState("");
  const [provider, setProvider] = useState("");
  const [renewSoon, setRenewSoon] = useState(false);

  const brands = useMemo(() => {
    const m = new Map<string, string>();
    rows.forEach((r) => m.set(r.brand, r.brand_color ?? "#64748B"));
    return [...m.entries()];
  }, [rows]);
  const providers = useMemo(() => [...new Set(rows.map((r) => r.provider).filter(Boolean))] as string[], [rows]);

  const shown = rows.filter((r) => {
    const days = r.renews_on ? (new Date(r.renews_on).getTime() - Date.now()) / 864e5 : Infinity;
    return (!q || r.domain.includes(q.toLowerCase())) && (!brand || r.brand === brand) &&
      (!purpose || r.purpose === purpose) && (!status || r.status === status) &&
      (!provider || r.provider === provider) && (!renewSoon || (days >= 0 && days <= 30));
  });
  const count = (k: keyof DomainRow, v: string) => shown.filter((r) => r[k] === v).length;

  return (
    <main className="page">
      <div className="head"><h1>Domains <small>{shown.length}</small></h1></div>
      <section className="cards">
        <div className="card"><h3>BY BRAND</h3><Bars total={shown.length} items={brands.map(([b, c]) => ({ label: b, n: count("brand", b), color: c }))} /></div>
        <div className="card"><h3>BY PURPOSE</h3><Bars total={shown.length} items={(Object.keys(PURPOSES) as Purpose[]).map((k) => ({ label: PURPOSES[k], n: count("purpose", k), color: PURPOSE_COLORS[k] }))} /></div>
        <div className="card"><h3>BY STATUS</h3><Bars total={shown.length} items={(Object.keys(STATUSES) as Status[]).map((k) => ({ label: STATUSES[k], n: count("status", k), color: STATUS_COLORS[k] }))} /></div>
      </section>
      <div className="filters">
        <input placeholder="Search domains" value={q} onChange={(e) => setQ(e.target.value.trim())} />
        {[["", "All brands"], ...brands.map(([b]) => [b, b])].map(([v, l]) => (
          <button key={l} className={`pill${brand === v ? " on" : ""}`} onClick={() => setBrand(v)}>{l}</button>
        ))}
        <select className="pill" value={purpose} onChange={(e) => setPurpose(e.target.value)}>
          <option value="">Purpose: any</option>
          {Object.entries(PURPOSES).map(([k, l]) => <option key={k} value={k}>Purpose: {l}</option>)}
        </select>
        <select className="pill" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Status: any</option>
          {Object.entries(STATUSES).map(([k, l]) => <option key={k} value={k}>Status: {l}</option>)}
        </select>
        <select className="pill" value={provider} onChange={(e) => setProvider(e.target.value)}>
          <option value="">Provider: any</option>
          {providers.map((p) => <option key={p} value={p}>Provider: {p}</option>)}
        </select>
        <button className={`pill${renewSoon ? " on" : ""}`} onClick={() => setRenewSoon(!renewSoon)}>Renews in 30 days</button>
      </div>
      <div className="table-wrap">
        <table>
          <thead><tr>{["Domain", "Brand", "Purpose", "Status", "Provider", "Inboxes", "Spam 7d", "Blocklists", "Status since", "Renews", "Next action"].map((h) => <th key={h}>{h.toUpperCase()}</th>)}</tr></thead>
          <tbody>
            {shown.map((r) => {
              const spam = r.spam_rate_7d;
              const spamCls = spam == null ? "" : spam >= 0.2 ? "bad" : spam >= 0.05 ? "warn" : "ok";
              const lists = r.blocklists ?? [];
              return (
                <tr key={r.domain}>
                  <td className="mono">{r.domain}</td>
                  <td><i className="dot" style={{ background: r.brand_color ?? "#64748B" }} />{r.brand}</td>
                  <td><span className={`tag p-${r.purpose}`}>{PURPOSES[r.purpose]}</span></td>
                  <td><span className={`tag s-${r.status}`}>{STATUSES[r.status]}</span></td>
                  <td>{r.provider}</td>
                  <td>{r.inboxes ?? ""}</td>
                  <td className={spamCls}>{spam == null ? "" : `${(spam * 100).toFixed(1)}%`}</td>
                  <td className={lists.length ? "bad" : "ok"}>{lists.length ? lists.join(", ") : "Clear"}</td>
                  <td>{short(r.status_since)}</td>
                  <td>{short(r.renews_on, true)}</td>
                  <td>{r.next_action ?? "None"}</td>
                </tr>
              );
            })}
            {!shown.length && <tr><td colSpan={11} className="empty">No domains match these filters.</td></tr>}
          </tbody>
        </table>
      </div>
    </main>
  );
}
