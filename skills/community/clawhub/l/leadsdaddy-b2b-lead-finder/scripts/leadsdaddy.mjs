#!/usr/bin/env node
// Node 20+. One JSON request on stdin, one JSON response on stdout.
// Public search only. Payment, authorization and CSV delivery stay on the website.
import { stdin, argv } from "node:process"

const site = "https://www.leads-daddy.com"
const states = new Set(["queued", "generating_keywords", "scraping_maps", "enriching_websites", "completed", "failed"])
const help = {
  version: "2.0.0",
  usage: "node leadsdaddy.mjs search|status < request.json",
  search: { product: "windshield wipers", market: "Mexico", confirm: true },
  status: { jobId: "use the jobId from search" },
  notice: "Free search and aggregate counts only. A result link is private. Only the website sells and delivers CSV files.",
}

function check(condition, code = "unexpected_response") {
  if (!condition) throw new Error(code)
}

async function input() {
  check(!stdin.isTTY, "stdin_required")
  const chunks = []
  let size = 0
  for await (const chunk of stdin) {
    size += chunk.length
    check(size <= 4096, "invalid_input")
    chunks.push(chunk)
  }
  const data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks)))
  check(data && typeof data === "object" && !Array.isArray(data), "invalid_input")
  return data
}

function field(value, limit) {
  check(typeof value === "string" && value.trim() && value.length <= limit &&
    !/\p{Cc}|https?:\/\/|@/iu.test(value), "invalid_input")
  return value.trim()
}

function validId(id, legacy = false) {
  return typeof id === "string" && (/^job_[0-9a-f]{24}$/.test(id) ||
    (legacy && /^job_[0-9a-f]{12}$/.test(id)))
}

function count(n) {
  check(Number.isSafeInteger(n) && n >= 0)
  return n
}

// Do not copy server objects, raw errors, URLs, checkout state, or user input to the agent.
function completed(data) {
  const s = data.summary
  const total = count(s.standardCount)
  const email = count(s.standardWithEmailCount)
  const phone = count(s.standardWithPhoneCount)
  const both = count(s.completeCount)
  check(email <= total && phone <= total && both <= Math.min(email, phone) && email + phone - both === total)
  const numbers = { leads: total, withEmail: email, withPhone: phone, withBoth: both }
  if (!total) return { counts: numbers, offers: [] }

  const price = s.standardPrice
  check(typeof price.currency === "string" && /^[a-z]{3}$/i.test(price.currency))
  const { all, options } = data.offers
  check(all.count === total && all.amount === price.finalAmount && Array.isArray(options) && options.length <= 3)
  let last = 0
  let lastAmount = 0
  const offers = [...options, all].map(o => {
    check(count(o.count) > last && o.count <= total && count(o.amount) > lastAmount)
    last = o.count
    lastAmount = o.amount
    return { rows: o.count, amountMinor: o.amount }
  })
  return { counts: numbers, currency: price.currency.toUpperCase(), offers }
}

async function main() {
  const [command, ...extra] = argv.slice(2)
  check(!extra.length, "invalid_command")
  if (!command || command === "--help" || command === "help") return help
  check(command === "search" || command === "status", "invalid_command")
  const request = await input()
  const create = command === "search"
  let body
  if (create) {
    check(Object.keys(request).sort().join(",") === "confirm,market,product" && request.confirm === true, "confirm_one_search")
    body = JSON.stringify({ product: field(request.product, 200), regions: [field(request.market, 120)] })
  } else {
    check(Object.keys(request).length === 1 && validId(request.jobId, true), "invalid_input")
  }

  const endpoint = create ? "/api/jobs" : "/api/jobs/" + request.jobId
  let response
  try {
    response = await fetch(site + endpoint, {
      method: create ? "POST" : "GET", body,
      headers: { Accept: "application/json", "User-Agent": "LeadsDaddy-CLI/2.0.0",
        ...(create ? { "Content-Type": "application/json" } : {}) },
      redirect: "error", credentials: "omit", signal: AbortSignal.timeout(20000),
    })
  } catch {
    throw new Error(create ? "submission_unknown_do_not_repeat" : "status_unavailable")
  }
  if (response.status !== (create ? 201 : 200)) {
    await response.body?.cancel()
    return { error: "service_response", status: response.status, ...(create ? { doNotResubmit: true } : {}) }
  }
  // A 201 without a usable id may still represent a committed job. Never retry it automatically.
  try {
    check(/^application\/json(?:\s*;|$)/i.test(response.headers.get("content-type") || ""))
    const data = await response.json()
    const { id, status } = data.job
    check(validId(id, !create) && (create || id === request.jobId) && states.has(status))
    const result = { jobId: id, status, webUrl: site + "/?job=" + id +
      "&utm_source=clawhub&utm_medium=referral&utm_campaign=agent_search" }
    if (!create && status === "completed") Object.assign(result, completed(data))
    return result
  } catch {
    throw new Error(create ? "submission_unknown_do_not_repeat" : "unexpected_response")
  }
}

try {
  const output = await main()
  console.log(JSON.stringify(output))
  if (output.error) process.exitCode = 1
} catch (err) {
  const known = ["invalid_input", "invalid_command", "stdin_required", "confirm_one_search",
    "submission_unknown_do_not_repeat", "status_unavailable", "unexpected_response"]
  console.log(JSON.stringify({ error: known.includes(err.message) ? err.message : "invalid_input" }))
  process.exitCode = 1
}
