import { NextResponse } from "next/server";
import { sessionClient } from "@/lib/session";

// The sign in link lands here. Exchange the code for a session cookie, then go home.
export async function GET(req: Request) {
  const url = new URL(req.url);
  const code = url.searchParams.get("code");
  if (code) await (await sessionClient()).auth.exchangeCodeForSession(code);
  return NextResponse.redirect(new URL("/", url.origin));
}
