import { redirect } from "next/navigation";
import { sessionClient, currentRole } from "@/lib/session";
import type { DomainRow } from "@/lib/types";
import DomainsTable from "../domains-table";
import Shell from "../shell";

export const dynamic = "force-dynamic";

// Agency mode, read only client view. Reads with the client's own session. The view is
// security_invoker, so the client_users policies in schema.sql limit rows to this client.
// There is no write route a client login can use: import and sync refuse non team users.
export default async function ClientPage() {
  const { email, role } = await currentRole();
  if (role === "team") redirect("/");
  if (role === "none") {
    return <main className="page"><h1>Domains</h1><p className="err">This login has no access yet.</p></main>;
  }
  const db = await sessionClient();
  const { data, error } = await db.from("domain_inventory").select("*").order("brand").order("domain");
  if (error) {
    return <main className="page"><h1>Domains</h1><p className="err">Could not read domains: {error.message}</p></main>;
  }
  return <Shell email={email} client><DomainsTable rows={(data ?? []) as DomainRow[]} /></Shell>;
}
