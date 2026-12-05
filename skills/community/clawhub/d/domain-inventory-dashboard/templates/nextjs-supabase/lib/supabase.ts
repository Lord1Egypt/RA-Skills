import "server-only";
import { createClient } from "@supabase/supabase-js";
import { currentRole } from "./session";

// Server only. The service role key bypasses row level security, so only the import and
// sync routes use it, after authorized() passes. Pages never use it: they read with the
// signed in user's session (lib/session.ts). The "server-only" import makes the build
// fail if a client component imports this file.
export function serverClient() {
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !key) throw new Error("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set on the server");
  return createClient(url, key, { auth: { persistSession: false } });
}

// Import and sync accept either the ADMIN_TOKEN bearer (for scheduled jobs) or a signed in
// team member. Agency client logins are read only and are refused.
export async function authorized(req: Request): Promise<boolean> {
  const token = process.env.ADMIN_TOKEN;
  if (token && req.headers.get("authorization") === `Bearer ${token}`) return true;
  return (await currentRole()).role === "team";
}
