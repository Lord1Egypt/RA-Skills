import { a as newWorksheet, i as encodeWorksheetFile, n as MAX_WORKSHEET_FILE_BYTES, o as worksheetYears, r as decodeWorksheetFile, t as readLocal } from "./files-B_EDmyTQ.mjs";
import { writeFileSync } from "node:fs";
import { dollarCents, loadTaxCore } from "@taxfront/core/node";
// ../frontend/src/services/taxMoney.ts
/** Parse decimal dollar inputs into cents, including a loss when explicitly allowed. */
function parseTaxMoney(value, allowLoss = false) {
	const amount = value.replaceAll(",", "");
	if (allowLoss && amount.startsWith("-")) return -dollarCents(amount.slice(1));
	return dollarCents(amount);
}
// ../frontend/src/services/preferentialIncome.ts
var dollars$1 = (value) => BigInt(value) * 100n;
var thresholds = {
	2024: {
		single: {
			zeroRateMaxCents: dollars$1(47025),
			fifteenRateMaxCents: dollars$1(518900)
		},
		married_filing_jointly: {
			zeroRateMaxCents: dollars$1(94050),
			fifteenRateMaxCents: dollars$1(583750)
		},
		married_filing_separately: {
			zeroRateMaxCents: dollars$1(47025),
			fifteenRateMaxCents: dollars$1(291850)
		},
		head_of_household: {
			zeroRateMaxCents: dollars$1(63e3),
			fifteenRateMaxCents: dollars$1(551350)
		},
		qualifying_surviving_spouse: {
			zeroRateMaxCents: dollars$1(94050),
			fifteenRateMaxCents: dollars$1(583750)
		}
	},
	2025: {
		single: {
			zeroRateMaxCents: dollars$1(48350),
			fifteenRateMaxCents: dollars$1(533400)
		},
		married_filing_jointly: {
			zeroRateMaxCents: dollars$1(96700),
			fifteenRateMaxCents: dollars$1(600050)
		},
		married_filing_separately: {
			zeroRateMaxCents: dollars$1(48350),
			fifteenRateMaxCents: dollars$1(3e5)
		},
		head_of_household: {
			zeroRateMaxCents: dollars$1(64750),
			fifteenRateMaxCents: dollars$1(566700)
		},
		qualifying_surviving_spouse: {
			zeroRateMaxCents: dollars$1(96700),
			fifteenRateMaxCents: dollars$1(600050)
		}
	},
	2026: {
		single: {
			zeroRateMaxCents: dollars$1(49450),
			fifteenRateMaxCents: dollars$1(545500)
		},
		married_filing_jointly: {
			zeroRateMaxCents: dollars$1(98900),
			fifteenRateMaxCents: dollars$1(613700)
		},
		married_filing_separately: {
			zeroRateMaxCents: dollars$1(49450),
			fifteenRateMaxCents: dollars$1(306850)
		},
		head_of_household: {
			zeroRateMaxCents: dollars$1(66200),
			fifteenRateMaxCents: dollars$1(579600)
		},
		qualifying_surviving_spouse: {
			zeroRateMaxCents: dollars$1(98900),
			fifteenRateMaxCents: dollars$1(613700)
		}
	},
	2027: {
		single: {
			zeroRateMaxCents: dollars$1(51050),
			fifteenRateMaxCents: dollars$1(563200)
		},
		married_filing_jointly: {
			zeroRateMaxCents: dollars$1(102100),
			fifteenRateMaxCents: dollars$1(633600)
		},
		married_filing_separately: {
			zeroRateMaxCents: dollars$1(51050),
			fifteenRateMaxCents: dollars$1(316800)
		},
		head_of_household: {
			zeroRateMaxCents: dollars$1(68350),
			fifteenRateMaxCents: dollars$1(598400)
		},
		qualifying_surviving_spouse: {
			zeroRateMaxCents: dollars$1(102100),
			fifteenRateMaxCents: dollars$1(633600)
		}
	}
};
function preferentialRateThresholds(year, status) {
	const value = thresholds[year]?.[status];
	if (!value) throw new RangeError("Unsupported preferential-rate tax year or filing status.");
	return value;
}
var min = (left, right) => left < right ? left : right;
var max = (left, right) => left > right ? left : right;
var percent = (amount, rate) => (amount * rate + 50n) / 100n;
/**
* Limited Qualified Dividends and Capital Gain Tax Worksheet estimate.
* The caller supplies already-computed taxable income and confirms that the
* two income amounts qualify for the 0/15/20 percent worksheet.
*/
function estimatePreferentialIncomeTax(year, status, taxableIncomeCents, qualifiedDividendsCents, eligibleNetCapitalGainCents, ordinaryTax) {
	if ([
		taxableIncomeCents,
		qualifiedDividendsCents,
		eligibleNetCapitalGainCents
	].some((value) => value < 0n)) throw new RangeError("Preferential-income amounts must be nonnegative.");
	const limits = preferentialRateThresholds(year, status);
	const preferentialIncome = min(qualifiedDividendsCents + eligibleNetCapitalGainCents, taxableIncomeCents);
	const ordinaryTaxable = taxableIncomeCents - preferentialIncome;
	const zeroRate = min(preferentialIncome, max(limits.zeroRateMaxCents - ordinaryTaxable, 0n));
	const afterZero = preferentialIncome - zeroRate;
	const fifteenRate = min(afterZero, max(limits.fifteenRateMaxCents - ordinaryTaxable - zeroRate, 0n));
	const twentyRate = afterZero - fifteenRate;
	const regularTax = ordinaryTax(taxableIncomeCents);
	const preferentialTax = ordinaryTax(ordinaryTaxable) + percent(fifteenRate, 15n) + percent(twentyRate, 20n);
	return {
		qualifiedDividendsCents,
		eligibleNetCapitalGainCents,
		preferentialIncomeCents: preferentialIncome,
		ordinaryTaxableIncomeCents: ordinaryTaxable,
		zeroRateCents: zeroRate,
		fifteenRateCents: fifteenRate,
		twentyRateCents: twentyRate,
		regularTaxCents: regularTax,
		regularTaxIsLower: regularTax < preferentialTax,
		taxCents: min(preferentialTax, regularTax)
	};
}
// ../frontend/src/services/taxWorksheet.ts
var amount = (value, allowLoss = false) => parseTaxMoney(value === "" ? "0" : value, allowLoss);
function validateIncome(draft) {
	amount(draft.wages);
	amount(draft.otherIncome);
	if (amount(draft.qualifiedDividends) + amount(draft.eligibleNetCapitalGain) > 0n && !draft.preferentialConfirmed) throw new RangeError("Confirm that the qualified dividends and eligible net capital gain fit the limited preferential-rate worksheet.");
	amount(draft.netProfit, true);
	amount(draft.coveredWages);
}
function validateWorksheetStep(draft, step) {
	if (step === 1) validateIncome(draft);
	else if (step === 2) {
		amount(draft.adjustments);
		if (draft.deductionMode === "standard") {
			if (!draft.standardConfirmed) throw new RangeError("Confirm eligibility for the base standard deduction.");
		} else if (draft.deductionMode === "entered") parseTaxMoney(draft.enteredDeduction);
		else throw new RangeError("Choose how to enter your federal deduction.");
	} else if (step === 3) {
		if (draft.nj) parseTaxMoney(draft.njIncome);
		if (draft.comparePayments) {
			amount(draft.federalWithholding);
			amount(draft.estimatedPayments);
		}
	}
}
/** Map the Rust estimate to the existing review/PDF model. Not a Form 1040 return. */
function estimateWorksheet(core, draft) {
	for (const step of [
		1,
		2,
		3
	]) validateWorksheetStep(draft, step);
	const qualifiedDividends = amount(draft.qualifiedDividends);
	const eligibleNetCapitalGain = amount(draft.eligibleNetCapitalGain);
	const hasPreferentialIncome = qualifiedDividends + eligibleNetCapitalGain > 0n;
	const estimate = core.estimateFederalReturn({
		year: draft.year,
		filingStatus: draft.filingStatus,
		wagesCents: amount(draft.wages),
		otherOrdinaryIncomeCents: amount(draft.otherIncome),
		netProfitCents: amount(draft.netProfit, true),
		coveredWagesCents: amount(draft.coveredWages),
		otherAdjustmentsCents: amount(draft.adjustments),
		deduction: draft.deductionMode === "standard" ? { kind: "confirmed_base_standard" } : {
			kind: "entered",
			cents: parseTaxMoney(draft.enteredDeduction)
		},
		payments: draft.comparePayments && !hasPreferentialIncome ? {
			withholdingCents: amount(draft.federalWithholding),
			estimatedPaymentsCents: amount(draft.estimatedPayments)
		} : void 0
	});
	const agi = estimate.adjustedGrossIncomeCents + qualifiedDividends + eligibleNetCapitalGain;
	const taxableIncome = agi > estimate.deductionCents ? agi - estimate.deductionCents : 0n;
	const preferential = hasPreferentialIncome ? estimatePreferentialIncomeTax(draft.year, draft.filingStatus, taxableIncome, qualifiedDividends, eligibleNetCapitalGain, (cents) => core.ordinaryTaxCents(draft.year, draft.filingStatus, cents)) : null;
	const federal = preferential?.taxCents ?? estimate.ordinaryIncomeTaxCents;
	const includedFederalTax = federal + estimate.selfEmployment.taxCents;
	const nj = draft.nj ? core.stateIncomeTaxCents(draft.year, "NJ", draft.filingStatus, parseTaxMoney(draft.njIncome)) : null;
	let payments = null;
	if (draft.comparePayments) {
		const total = amount(draft.federalWithholding) + amount(draft.estimatedPayments);
		payments = {
			includedTax: includedFederalTax,
			total,
			difference: total - includedFederalTax
		};
	}
	return {
		ordinaryIncome: estimate.ordinaryIncomeCents,
		qualifiedDividends,
		eligibleNetCapitalGain,
		preferential,
		agi,
		deduction: estimate.deductionCents,
		taxableIncome,
		federal,
		se: estimate.selfEmployment,
		nj,
		payments
	};
}
var paymentLimitations = "Federal comparison only; not a refund or amount due. Credits, additional taxes, penalties and prior-year applied overpayments are excluded.";
var worksheetLimitations = "This is not total return liability. Preferential rates cover only confirmed qualified dividends and eligible 0%/15%/20% net capital gain; Schedule D special categories, credits, additional taxes, tax tables and filing-specific rounding are excluded. NJ thresholds, credits and allocations are not modeled. No forms have been generated or filed.";
// ../frontend/src/services/usTaxesSave.ts
var MAX_USTAXES_BYTES = 1048576;
var statuses = /* @__PURE__ */ new Map([
	["S", "single"],
	["Single", "single"],
	["MFJ", "married_filing_jointly"],
	["MFS", "married_filing_separately"],
	["HOH", "head_of_household"],
	["QSS", "qualifying_surviving_spouse"],
	["QW", "qualifying_surviving_spouse"]
]);
function requireValid(condition) {
	if (!condition) throw new Error("Invalid UsTaxes save.");
}
function record(value) {
	requireValid(typeof value === "object" && value !== null && !Array.isArray(value));
	return value;
}
function rows(value) {
	requireValid(Array.isArray(value));
	return value.map(record);
}
function cents(value) {
	requireValid(typeof value === "number" && Number.isFinite(value) && value >= 0);
	return dollarCents(String(value));
}
function optionalCents(value) {
	return value === void 0 ? 0n : cents(value);
}
function dollars(value) {
	return String(value / 100n) + "." + String(value % 100n).padStart(2, "0");
}
function investmentIncome(forms, exclusions) {
	let interest = 0n;
	let ordinaryDividends = 0n;
	let qualifiedDividends = 0n;
	for (const entry of forms) {
		requireValid(typeof entry.type === "string" && entry.type.length > 0);
		const form = record(entry.form);
		if (entry.type === "INT") interest += cents(form.income);
		else if (entry.type === "DIV") {
			const total = cents(form.dividends);
			const qualified = optionalCents(form.qualifiedDividends);
			requireValid(qualified <= total);
			ordinaryDividends += total - qualified;
			qualifiedDividends += qualified;
			if (form.totalCapitalGainsDistributions) exclusions.add("Capital gain distributions");
		} else exclusions.add(entry.type === "B" ? "1099-B transactions" : "Other 1099 forms");
	}
	return {
		interest,
		ordinaryDividends,
		qualifiedDividends
	};
}
var otherLists = {
	realEstate: "Real estate",
	f1098es: "Student loan interest",
	f3921s: "Stock options",
	scheduleK1Form1065s: "Partnership K-1s",
	stateResidencies: "State information",
	healthSavingsAccounts: "HSAs",
	credits: "Credits",
	individualRetirementArrangements: "IRAs"
};
function readYear(year, value) {
	const data = record(value);
	const taxpayer = record(data.taxPayer);
	requireValid(taxpayer.filingStatus === void 0 || typeof taxpayer.filingStatus === "string");
	const filingStatus = statuses.get(String(taxpayer.filingStatus));
	const wages = rows(data.w2s);
	const payments = rows(data.estimatedTaxes);
	const forms = rows(data.f1099s);
	const exclusions = /* @__PURE__ */ new Set();
	if (data.itemizedDeductions !== void 0) {
		record(data.itemizedDeductions);
		exclusions.add("Itemized deductions");
	}
	for (const [field, label] of Object.entries(otherLists)) if (data[field] !== void 0) {
		requireValid(Array.isArray(data[field]));
		if (data[field].length) exclusions.add(label);
	}
	return {
		year,
		filingStatus,
		w2Count: wages.length,
		form1099Count: forms.length,
		paymentCount: payments.length,
		wages: wages.reduce((sum, w2) => sum + cents(w2.income), 0n),
		withholding: wages.reduce((sum, w2) => sum + optionalCents(w2.fedWithholding), 0n),
		payments: payments.reduce((sum, entry) => sum + cents(entry.payment), 0n),
		...investmentIncome(forms, exclusions),
		exclusions: [...exclusions]
	};
}
function decodeUsTaxesSave(original) {
	requireValid(new TextEncoder().encode(original).length <= MAX_USTAXES_BYTES);
	const data = record(JSON.parse(original));
	requireValid(!("format" in data) && !("inputs" in data) && Array.isArray(data.assets));
	const years = /* @__PURE__ */ new Map();
	for (const [key, value] of Object.entries(data)) {
		if (!/^Y[1-9]\d{3}$/.test(key)) continue;
		const year = Number(key.slice(1));
		const entry = readYear(year, value);
		for (const total of [
			entry.wages,
			entry.withholding,
			entry.payments,
			entry.interest + entry.ordinaryDividends,
			entry.qualifiedDividends
		]) requireValid(total <= BigInt(Number.MAX_SAFE_INTEGER));
		years.set(year, entry);
	}
	requireValid(typeof data.activeYear === "string" && /^Y[1-9]\d{3}$/.test(data.activeYear));
	const activeYear = Number(data.activeYear.slice(1));
	requireValid(years.has(activeYear));
	return {
		original,
		activeYear,
		years
	};
}
/** Only these aggregate fields can leave the preview. Never spread source objects into the draft. */
function toWorksheet(input) {
	if (!worksheetYears.includes(input.year) || !input.filingStatus) return null;
	return {
		...newWorksheet(),
		year: input.year,
		filingStatus: input.filingStatus,
		wages: dollars(input.wages),
		otherIncome: dollars(input.interest + input.ordinaryDividends),
		qualifiedDividends: dollars(input.qualifiedDividends),
		comparePayments: input.withholding > 0n || input.payments > 0n,
		federalWithholding: dollars(input.withholding),
		estimatedPayments: dollars(input.payments)
	};
}
// src/cli.mjs
function check(ok) {
	if (!ok) throw new Error("Invalid input or missing confirmation.");
}
function exportDraft(draft, out) {
	writeFileSync(out, encodeWorksheetFile(draft), {
		flag: "wx",
		mode: 384
	});
}
function usTaxes(command, input, args) {
	const save = decodeUsTaxesSave(readLocal(input, MAX_USTAXES_BYTES));
	if (command === "preview") {
		check(!args.length);
		return { years: [...save.years.values()].map((entry) => ({
			year: entry.year,
			supported: Boolean(toWorksheet(entry)),
			w2Count: entry.w2Count,
			form1099Count: entry.form1099Count,
			paymentCount: entry.paymentCount,
			exclusions: entry.exclusions
		})) };
	}
	const [out, option, year, consent] = args;
	check(args.length === 4 && option === "--year" && /^\d{4}$/.test(year) && consent === "--confirm");
	const selected = save.years.get(Number(year));
	check(selected);
	const draft = toWorksheet(selected);
	check(draft);
	exportDraft(draft, out);
	return {
		year: draft.year,
		exclusions: selected.exclusions,
		partial: true
	};
}
async function run([command, input, ...args]) {
	if (command === "preview" || command === "convert") return usTaxes(command, input, args);
	const draft = decodeWorksheetFile(readLocal(input, MAX_WORKSHEET_FILE_BYTES));
	if (command === "export") {
		check(args.length === 1);
		exportDraft(draft, args[0]);
		return {
			year: draft.year,
			version: 2
		};
	}
	check(command === "review" && args.every((flag) => [
		"--confirm-standard",
		"--confirm-preferential",
		"--confirm-blanks-zero"
	].includes(flag)));
	draft.standardConfirmed = args.includes("--confirm-standard");
	if (draft.standardConfirmed && !draft.deductionMode) draft.deductionMode = "standard";
	draft.preferentialConfirmed = args.includes("--confirm-preferential");
	const fields = [
		"wages",
		"otherIncome",
		"qualifiedDividends",
		"eligibleNetCapitalGain",
		"netProfit",
		"coveredWages",
		"adjustments"
	];
	if (draft.comparePayments) fields.push("federalWithholding", "estimatedPayments");
	const blanks = fields.filter((key) => draft[key] === "");
	if (blanks.length && !args.includes("--confirm-blanks-zero")) return { needsConfirmation: blanks };
	if (!draft.deductionMode) return { needsConfirmation: ["deductionMode"] };
	if (draft.deductionMode === "standard" && !draft.standardConfirmed) return { needsConfirmation: ["standardConfirmed"] };
	const estimate = estimateWorksheet(await loadTaxCore(), draft);
	return {
		year: draft.year,
		unit: "USD cents",
		estimate,
		worksheetLimitations,
		paymentLimitations
	};
}
try {
	const result = await run(process.argv.slice(2));
	console.log(JSON.stringify(result, (_, item) => typeof item === "bigint" ? item.toString() : item));
	if (result.needsConfirmation) process.exitCode = 2;
} catch {
	console.error("Check the file, year, amounts, confirmations and command. Output must be a new file.");
	process.exitCode = 1;
}
