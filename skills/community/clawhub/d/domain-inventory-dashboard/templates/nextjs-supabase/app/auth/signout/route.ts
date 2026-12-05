import { NextResponse } from "next/server";
import { sessionClient } from "@/lib/session";

export async function POST(req: Request) {
  await (await sessionClient()).auth.signOut();
  return NextResponse.redirect(new URL("/login", req.url), { status: 303 });
}
