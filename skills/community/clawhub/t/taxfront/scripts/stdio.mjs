import { a as newWorksheet, i as encodeWorksheetFile, t as readLocal } from "./files-B_EDmyTQ.mjs";
import { loadTaxCore } from "@taxfront/core/node";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
// ../functions/src/agentYear.ts
/** Accept the legacy string year, but never a conflicting or undated record. */
function matchesDocumentYear(doc, year) {
	const values = [doc.taxYear, doc.tax_year].filter((value) => value != null);
	return values.length > 0 && values.every((value) => value === year || value === String(year));
}
// ../functions/src/semantic/taxFields.ts
/**
* Canonical tax field and metric definitions.
*
* Single source of truth for document classification, extracted-field aliases,
* and income aggregation. The accountant and auditor tool sets both read from
* here so their numbers cannot drift apart.
*
* Field names written by the extractor live in flows/extractor.ts; the alias
* lists below are the union of that schema plus the legacy names older
* documents may still carry.
*/
/**
* Coerce a primitive to text. Objects and arrays yield "" rather than
* "[object Object]" — extracted data comes from a model's JSON, so a nested
* object in a scalar field is possible and must not become a garbage value.
*/
function asText(val) {
	if (typeof val === "string") return val;
	if (typeof val === "number" || typeof val === "boolean") return String(val);
	return "";
}
/** Parse a monetary value that may arrive as a number, "1,234.56", or "$1,234.56". */
function safeFloat(val) {
	if (typeof val === "number") return Number.isNaN(val) ? 0 : val;
	const text = asText(val);
	if (!text) return 0;
	const n = Number.parseFloat(text.replace(/[,$]/g, "").trim());
	return Number.isNaN(n) ? 0 : n;
}
/** First alias present on the record wins; absent or unparseable yields 0. */
function pickAmount(ext, aliases) {
	for (const alias of aliases) if (ext[alias] != null) return safeFloat(ext[alias]);
	return 0;
}
/** Canonical alias chains, most specific name first. */
var FIELD_ALIASES = {
	wages: [
		"wages",
		"gross_wages",
		"income"
	],
	federalWithheld: ["federal_tax_withheld", "federal_income_tax"],
	stateWithheld: ["state_tax_withheld", "state_income_tax"],
	socialSecurityWithheld: ["social_security_tax_withheld", "ss_withheld"],
	medicareWithheld: ["medicare_tax_withheld", "medicare_withheld"],
	selfEmployment: [
		"nonemployee_compensation",
		"net_profit",
		"income",
		"amount"
	],
	interest: [
		"interest_income",
		"income",
		"amount"
	],
	dividends: [
		"total_dividends",
		"ordinary_dividends",
		"income",
		"amount"
	],
	mortgageInterest: [
		"mortgage_interest",
		"interest_paid",
		"amount"
	],
	donation: ["donation_amount", "amount"],
	employerEin: ["employer_ein", "ein"],
	form1040Income: [
		"total_income",
		"agi",
		"income"
	],
	genericIncome: ["income", "amount"]
};
/** Uppercase and strip separators so "1099-INT", "1099 int" and "1099int" all match. */
function normalizeDocType(documentType) {
	return asText(documentType).toUpperCase().replace(/[-\s_]/g, "");
}
function classifyDocument(documentType) {
	const t = normalizeDocType(documentType);
	if (t.includes("W2")) return "W2";
	if (t.includes("1099NEC") || t.includes("NEC") || t.includes("SCHEDULEC")) return "SELF_EMPLOYMENT";
	if (t.includes("1099INT") || t.includes("1099") && t.includes("INT")) return "INTEREST";
	if (t.includes("1099DIV") || t.includes("1099") && t.includes("DIV")) return "DIVIDEND";
	if (t.includes("1098") || t.includes("MORTGAGE")) return "MORTGAGE";
	if (t.includes("CHARITABLE") || t.includes("DONATION") || t.includes("RECEIPT")) return "DONATION";
	if (t.includes("1040")) return "FORM_1040";
	return "OTHER";
}
/** Extracted payload of a document, tolerating the legacy `metadata` key. */
function extractedFieldsOf(doc) {
	return doc.extractedData ?? doc.metadata ?? {};
}
/**
* The income figure carried by a single document, chosen by its category.
* Used for per-document audit checks, where there is no aggregate to draw on.
*/
function documentIncome(ext, category) {
	switch (category) {
		case "W2": return pickAmount(ext, FIELD_ALIASES.wages);
		case "SELF_EMPLOYMENT": return pickAmount(ext, FIELD_ALIASES.selfEmployment);
		case "INTEREST": return pickAmount(ext, FIELD_ALIASES.interest);
		case "DIVIDEND": return pickAmount(ext, FIELD_ALIASES.dividends);
		case "FORM_1040": return pickAmount(ext, FIELD_ALIASES.form1040Income);
		case "MORTGAGE":
		case "DONATION": return 0;
		default: return pickAmount(ext, FIELD_ALIASES.genericIncome);
	}
}
function emptyByCategory() {
	return {
		W2: [],
		SELF_EMPLOYMENT: [],
		INTEREST: [],
		DIVIDEND: [],
		MORTGAGE: [],
		DONATION: [],
		FORM_1040: [],
		OTHER: []
	};
}
/**
* Aggregate every income and withholding figure across a user's documents.
*
* A Form 1040 is classified and returned but contributes nothing to
* `totalIncome` — it restates income already counted from the source documents.
*/
function collectIncome(docs) {
	const agg = {
		w2Wages: 0,
		selfEmploymentIncome: 0,
		interestIncome: 0,
		dividendIncome: 0,
		otherIncome: 0,
		totalIncome: 0,
		federalWithheld: 0,
		stateWithheld: 0,
		socialSecurityWithheld: 0,
		medicareWithheld: 0,
		itemizableExpenses: {},
		sources: [],
		unprocessedDocuments: [],
		documentsByCategory: emptyByCategory()
	};
	for (const doc of docs) {
		const ext = extractedFieldsOf(doc);
		const category = classifyDocument(doc.documentType);
		const documentId = asText(doc.id) || "unknown";
		const documentName = asText(doc.name) || asText(doc.id) || "unknown";
		const documentType = asText(doc.documentType) || "unknown";
		agg.documentsByCategory[category].push(doc);
		if (Object.keys(ext).length === 0) {
			agg.unprocessedDocuments.push(documentName);
			continue;
		}
		const amount = documentIncome(ext, category);
		let federalWithheld = 0;
		switch (category) {
			case "W2":
				agg.w2Wages += amount;
				federalWithheld = pickAmount(ext, FIELD_ALIASES.federalWithheld);
				agg.federalWithheld += federalWithheld;
				agg.stateWithheld += pickAmount(ext, FIELD_ALIASES.stateWithheld);
				agg.socialSecurityWithheld += pickAmount(ext, FIELD_ALIASES.socialSecurityWithheld);
				agg.medicareWithheld += pickAmount(ext, FIELD_ALIASES.medicareWithheld);
				break;
			case "SELF_EMPLOYMENT":
				agg.selfEmploymentIncome += amount;
				break;
			case "INTEREST":
				agg.interestIncome += amount;
				break;
			case "DIVIDEND":
				agg.dividendIncome += amount;
				break;
			case "MORTGAGE": {
				const interest = pickAmount(ext, FIELD_ALIASES.mortgageInterest);
				if (interest > 0) agg.itemizableExpenses.mortgageInterest = (agg.itemizableExpenses.mortgageInterest ?? 0) + interest;
				break;
			}
			case "DONATION": {
				const donation = pickAmount(ext, FIELD_ALIASES.donation);
				if (donation > 0) agg.itemizableExpenses.charitableContributions = (agg.itemizableExpenses.charitableContributions ?? 0) + donation;
				break;
			}
			case "FORM_1040": break;
			default: agg.otherIncome += amount;
		}
		if (amount > 0 && category !== "FORM_1040") agg.sources.push({
			category,
			documentId,
			documentName,
			documentType,
			amount,
			federalWithheld
		});
	}
	agg.totalIncome = agg.w2Wages + agg.selfEmploymentIncome + agg.interestIncome + agg.dividendIncome + agg.otherIncome;
	return agg;
}
function round2(n) {
	return Math.round(n * 100) / 100;
}
// ../functions/src/semantic/extractionContract.ts
var FORM_FIELDS = {
	"W-2": {
		money: [
			"wages",
			"federal_tax_withheld",
			"state_tax_withheld",
			"social_security_tax_withheld",
			"medicare_tax_withheld",
			"state_wages"
		],
		text: ["employer_ein", "employer_name"]
	},
	"1099-NEC": {
		money: ["nonemployee_compensation"],
		text: ["payer_name", "payer_ein"]
	},
	"1099-INT": {
		money: ["interest_income"],
		text: ["payer_name", "payer_ein"]
	},
	"1099-DIV": {
		money: [
			"total_dividends",
			"ordinary_dividends",
			"qualified_dividends"
		],
		text: ["payer_name", "payer_ein"]
	},
	"1098": {
		money: [
			"mortgage_interest",
			"outstanding_principal",
			"points_paid"
		],
		text: ["lender_name"]
	},
	"1040": {
		money: [
			"total_income",
			"agi",
			"taxable_income",
			"total_tax",
			"refund_amount"
		],
		text: []
	},
	"Schedule-C": {
		money: [
			"gross_receipts",
			"total_expenses",
			"net_profit"
		],
		text: ["business_name"]
	},
	"Schedule-SE": {
		money: [],
		text: []
	},
	"8843": {
		money: [],
		text: []
	},
	other: {
		money: [],
		text: []
	}
};
var labels = new Map(Object.keys(FORM_FIELDS).map((label) => [normalizeDocType(label), label]));
var allowedFields = Object.entries(FORM_FIELDS).map(([label, fields]) => `${label}: ${[...fields.money, ...fields.text].join(", ") || "empty object"}`).join("\n");
`${Object.keys(FORM_FIELDS).join(", ")}${allowedFields}`;
/** Older records store form labels in type; newer uploads use type for the file MIME. */
function summaryFormType(data) {
	for (const value of [data.documentType, data.type]) {
		if (typeof value !== "string" || !value.trim() || value.includes("/")) continue;
		return labels.get(normalizeDocType(value)) ?? value.trim();
	}
	return "unknown";
}
// src/tools.ts
var taxYear = z.number().int().min(2024).max(2027);
var filingStatus = z.enum([
	"single",
	"married_filing_jointly",
	"married_filing_separately",
	"head_of_household",
	"qualifying_surviving_spouse"
]);
var cents = z.number().int().min(0).max(0xe8d4a51000).describe("Whole US cents");
var taxable = {
	taxYear,
	filingStatus,
	taxableIncomeCents: cents
};
var schedule = {
	netProfitCents: cents.min(-0xe8d4a51000),
	coveredWagesCents: cents
};
var federal = z.object({
	taxYear,
	filingStatus,
	...schedule,
	wagesCents: cents,
	otherOrdinaryIncomeCents: cents,
	otherAdjustmentsCents: cents,
	deduction: z.union([z.object({ kind: z.literal("confirmed_base_standard") }).strict(), z.object({
		kind: z.literal("entered"),
		cents
	}).strict()]),
	payments: z.object({
		withholdingCents: cents,
		estimatedPaymentsCents: cents
	}).strict().optional()
}).strict();
function estimate(core, x) {
	return core.estimateFederalReturn({
		year: x.taxYear,
		filingStatus: x.filingStatus,
		wagesCents: BigInt(x.wagesCents),
		netProfitCents: BigInt(x.netProfitCents),
		coveredWagesCents: BigInt(x.coveredWagesCents),
		otherOrdinaryIncomeCents: BigInt(x.otherOrdinaryIncomeCents),
		otherAdjustmentsCents: BigInt(x.otherAdjustmentsCents),
		deduction: x.deduction.kind === "entered" ? {
			kind: "entered",
			cents: BigInt(x.deduction.cents)
		} : x.deduction,
		payments: x.payments && {
			withholdingCents: BigInt(x.payments.withholdingCents),
			estimatedPaymentsCents: BigInt(x.payments.estimatedPaymentsCents)
		}
	});
}
var forms = /* @__PURE__ */ new Set([
	"W-2",
	"1099-NEC",
	"1099-INT",
	"1099-DIV",
	"1098",
	"1040",
	"Schedule-C",
	"Schedule-SE",
	"8843"
]);
var statuses = /* @__PURE__ */ new Set([
	"processed",
	"pending",
	"processing",
	"uploaded",
	"error"
]);
var maxRows = 100;
var incomeFields = /* @__PURE__ */ new Map([
	["W-2", FIELD_ALIASES.wages],
	["1099-NEC", FIELD_ALIASES.selfEmployment],
	["1099-INT", FIELD_ALIASES.interest],
	["1099-DIV", FIELD_ALIASES.dividends],
	["Schedule-C", FIELD_ALIASES.selfEmployment]
]);
function hasAmount(doc, aliases) {
	const fields = extractedFieldsOf(doc);
	const key = aliases.find((alias) => fields[alias] != null);
	if (!key) return false;
	const value = fields[key];
	if (typeof value === "number") return Number.isFinite(value);
	return typeof value === "string" && value.length <= 32 && /^-?\$?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(value.trim());
}
function summarize(docs, limited) {
	const processed = docs.filter((d) => d.status === "processed" && incomeFields.has(d.documentType));
	const usable = processed.filter((d) => hasAmount(d, incomeFields.get(d.documentType) ?? []));
	const income = collectIncome(usable);
	function covered(forms, amount, aliases) {
		const group = processed.filter((d) => forms.includes(d.documentType));
		return group.length > 0 && group.every((d) => usable.includes(d) && (!aliases || hasAmount(d, aliases))) ? round2(amount) : null;
	}
	return {
		documentsWithFields: usable.length,
		excludedDocuments: docs.length - usable.length,
		totalsUSD: usable.length && !limited ? {
			totalIncome: usable.length === processed.length ? round2(income.totalIncome) : null,
			w2Wages: covered(["W-2"], income.w2Wages),
			interest: covered(["1099-INT"], income.interestIncome),
			dividends: covered(["1099-DIV"], income.dividendIncome),
			selfEmploymentIncome: covered(["Schedule-C", "1099-NEC"], income.selfEmploymentIncome),
			federalWithheld: covered(["W-2"], income.federalWithheld, FIELD_ALIASES.federalWithheld),
			stateWithheld: covered(["W-2"], income.stateWithheld, FIELD_ALIASES.stateWithheld)
		} : null,
		limitation: "Processed local income forms only. Withholding covers W-2s only. Null means unavailable. Check duplicates, missing years and excluded forms. Totals are not taxable income."
	};
}
function project(rows, uid, year, inventory) {
	const docs = rows.filter((d) => d.userId === uid && matchesDocumentYear(d, year)).slice(0, maxRows).map((d) => {
		const label = summaryFormType(d);
		return {
			documentType: forms.has(label) ? label : "other",
			status: typeof d.status === "string" && statuses.has(d.status) ? d.status : "unknown",
			extractedData: d.extractedData ?? d.metadata
		};
	});
	const counts = {
		taxYear: year,
		documentCount: docs.length,
		truncated: rows.length >= maxRows
	};
	if (inventory) return {
		...counts,
		documents: docs.map(({ documentType, status }) => ({
			documentType,
			status
		}))
	};
	return {
		...counts,
		...summarize(docs, counts.truncated)
	};
}
var annotations = {
	readOnlyHint: true,
	destructiveHint: false,
	idempotentHint: true,
	openWorldHint: false
};
var limitation = "Estimate only. Payment differences are neither refunds nor amounts due. Excludes special rates, credits and filing adjustments outside the engine.";
function result(value) {
	const text = JSON.stringify(value, (_, item) => {
		if (typeof item === "bigint") {
			if (!Number.isSafeInteger(Number(item))) throw new RangeError("Unsafe integer amount");
			return Number(item);
		}
		if (typeof item === "number" && !Number.isFinite(item)) throw new RangeError("Non-finite total");
		return item;
	});
	return {
		content: [{
			type: "text",
			text
		}],
		structuredContent: JSON.parse(text)
	};
}
function makeServer(account) {
	const server = new McpServer({
		name: "taxfront",
		version: "1.0.0"
	});
	function tool(name, description, fields, run) {
		const inputSchema = z.object(fields).strict();
		server.registerTool(name, {
			description,
			annotations,
			inputSchema
		}, async (args) => {
			try {
				return result(await run(inputSchema.parse(args)));
			} catch {
				return {
					isError: true,
					content: [{
						type: "text",
						text: "Unable to complete this request. Check inputs or retry later."
					}]
				};
			}
		});
	}
	tool("base_deduction", "Base standard deduction, excluding eligibility and additional adjustments.", {
		taxYear,
		filingStatus
	}, async (x) => ({
		taxYear: x.taxYear,
		baseCents: (await loadTaxCore()).baseStandardDeductionCents(x.taxYear, x.filingStatus)
	}));
	tool("ordinary_tax", "Federal ordinary rate schedule on taxable income, in cents.", taxable, async (x) => {
		const core = await loadTaxCore();
		const income = BigInt(x.taxableIncomeCents);
		return {
			taxYear: x.taxYear,
			taxCents: core.ordinaryTaxCents(x.taxYear, x.filingStatus, income),
			marginalRatePercent: core.marginalRatePercent(x.taxYear, x.filingStatus, income),
			limitation
		};
	});
	tool("nj_income_tax", "NJ rate schedule on NJ taxable income in cents, before credits.", taxable, async (x) => ({
		taxYear: x.taxYear,
		taxCents: (await loadTaxCore()).stateIncomeTaxCents(x.taxYear, "NJ", x.filingStatus, BigInt(x.taxableIncomeCents)),
		limitation
	}));
	tool("self_employment", "Ordinary Schedule SE per person, excluding additional Medicare tax and optional methods.", {
		taxYear,
		...schedule
	}, async (x) => ({
		taxYear: x.taxYear,
		...(await loadTaxCore()).selfEmploymentTax(x.taxYear, BigInt(x.netProfitCents), BigInt(x.coveredWagesCents))
	}));
	tool("estimate_federal_return", "Limited ordinary federal estimate. Confirm deductions. All amounts in cents.", federal.shape, async (x) => ({
		taxYear: x.taxYear,
		...estimate(await loadTaxCore(), x),
		limitation
	}));
	tool("compare_tax_scenarios", "Compare two ordinary federal estimates. Delta is proposed minus baseline in cents.", {
		baseline: federal,
		proposed: federal
	}, async (x) => {
		const core = await loadTaxCore();
		const baseline = estimate(core, x.baseline);
		const proposed = estimate(core, x.proposed);
		return {
			baseline: {
				taxYear: x.baseline.taxYear,
				...baseline
			},
			proposed: {
				taxYear: x.proposed.taxYear,
				...proposed
			},
			taxDeltaCents: proposed.includedFederalTaxCents - baseline.includedFederalTaxCents,
			limitation
		};
	});
	const amount = z.string().max(32).optional().describe("Decimal dollars, blank if unknown");
	tool("create_worksheet", "Create a local TaxFront v2 input draft. Amounts are decimal USD strings. Never sends or writes a file.", {
		year: taxYear,
		filingStatus,
		wages: amount,
		otherIncome: amount,
		netProfit: amount,
		coveredWages: amount,
		qualifiedDividends: amount,
		eligibleNetCapitalGain: amount,
		adjustments: amount,
		enteredDeduction: amount,
		deductionMode: z.enum([
			"standard",
			"entered",
			""
		]).optional(),
		nj: z.boolean().optional(),
		njIncome: amount,
		comparePayments: z.boolean().optional(),
		federalWithholding: amount,
		estimatedPayments: amount
	}, (x) => {
		const text = encodeWorksheetFile({
			...newWorksheet(),
			...x
		});
		return JSON.parse(text);
	});
	if (account) {
		const byYear = { taxYear: z.number().int().min(1e3).max(9999) };
		tool("get_tax_summary", "Read the selected local snapshot's year-specific aggregate amounts in USD.", byYear, (x) => project(account.rows, account.uid, x.taxYear, false));
		tool("list_tax_documents", "Read form types and processing status in the selected local snapshot and year.", byYear, (x) => project(account.rows, account.uid, x.taxYear, true));
	}
	return server;
}
// src/stdio.mjs
function snapshot(args) {
	if (!args.length) return void 0;
	if (args.length !== 2 || args[0] !== "--documents") throw new Error("Expected --documents and a file.");
	const { documents } = JSON.parse(readLocal(args[1], 1048576));
	if (!Array.isArray(documents) || !documents.length || documents.length > 100) throw new Error("Invalid snapshot size.");
	const uid = documents[0].userId;
	if (typeof uid !== "string" || !uid.trim() || documents.some((row) => row.userId !== uid)) throw new Error("Expected documents from one account.");
	return {
		uid,
		rows: documents
	};
}
try {
	await makeServer(snapshot(process.argv.slice(2))).connect(new StdioServerTransport());
} catch {
	console.error("Cannot start. Use no arguments or --documents with one valid local snapshot.");
	process.exitCode = 1;
}
