"use client";
import { useState } from "react";
import { createBrowserClient } from "@supabase/ssr";

// Email sign in link. Only people with a row in team_members or client_users see data;
// anyone else who signs in sees an empty page, because row level security returns nothing.
export default function Login() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  async function send(e: React.FormEvent) {
    e.preventDefault();
    const db = createBrowserClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!);
    const { error } = await db.auth.signInWithOtp({
      email, options: { emailRedirectTo: `${window.location.origin}/auth/callback`, shouldCreateUser: false },
    });
    setMsg(error ? error.message : "Check your email for the sign in link.");
  }
  return (
    <main className="page login">
      <h1>Sign in</h1>
      <form onSubmit={send}>
        <input type="email" required placeholder="you@company.com" value={email} onChange={(e) => setEmail(e.target.value)} />
        <button className="pill on" type="submit">Send sign in link</button>
      </form>
      {msg && <p>{msg}</p>}
    </main>
  );
}
