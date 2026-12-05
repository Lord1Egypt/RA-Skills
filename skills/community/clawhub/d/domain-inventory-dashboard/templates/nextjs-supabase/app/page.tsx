import { redirect } from "next/navigation";
import { sessionClient, currentRole } from "@/lib/session";
import type { DomainRow } from "@/lib/types";
import DomainsTable from "./domains-table";
import Shell from "./shell";

export const dynamic = "force-dynamic";

// Team view. Reads the domain_inventory view with the signed in user's session, so row
// level security decides what comes back. Agency client logins are sent to /client.
export default async function Page() {
  const { email, role } = await currentRole();
  if (role === "client") redirect("/client");
  if (role === "none") {
    return <main className="page"><h1>Domains</h1><p className="err">This login has no access yet. Ask an admin to add it to team_members.</p></main>;
  }
  const db = await sessionClient();
  const { data, error } = await db.from("domain_inventory").select("*").order("brand").order("domain");
  if (error) {
    return <main className="page"><h1>Domains</h1><p className="err">Could not read domains: {error.message}</p></main>;
  }
  return <Shell email={email}><DomainsTable rows={(data ?? []) as DomainRow[]} /></Shell>;
}
