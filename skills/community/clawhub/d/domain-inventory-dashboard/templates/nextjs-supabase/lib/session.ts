import { cookies } from "next/headers";
import { createServerClient, type CookieOptions } from "@supabase/ssr";

type CookieList = { name: string; value: string; options: CookieOptions }[];

// Reads with the signed in user's session (public anon key plus row level security).
// What a user sees is decided by the policies in supabase/schema.sql, not by this code.
export async function sessionClient() {
  const store = await cookies();
  return createServerClient(publicUrl(), publicAnonKey(), {
    cookies: {
      getAll: () => store.getAll(),
      setAll: (list: CookieList) => {
        try { list.forEach(({ name, value, options }) => store.set(name, value, options)); } catch { /* read only in server components */ }
      },
    },
  });
}

export function publicUrl() {
  const v = process.env.NEXT_PUBLIC_SUPABASE_URL;
  if (!v) throw new Error("NEXT_PUBLIC_SUPABASE_URL must be set");
  return v;
}
export function publicAnonKey() {
  const v = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!v) throw new Error("NEXT_PUBLIC_SUPABASE_ANON_KEY must be set");
  return v;
}

// "team" sees every domain; "client" is an agency client login and sees only its own client.
export async function currentRole(): Promise<{ email: string | null; role: "team" | "client" | "none" }> {
  const db = await sessionClient();
  const { data: { user } } = await db.auth.getUser();
  if (!user) return { email: null, role: "none" };
  const { data: team } = await db.from("team_members").select("user_id").eq("user_id", user.id).maybeSingle();
  if (team) return { email: user.email ?? null, role: "team" };
  const { data: client } = await db.from("client_users").select("client_id").eq("user_id", user.id).maybeSingle();
  return { email: user.email ?? null, role: client ? "client" : "none" };
}
