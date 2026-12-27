import { closeSync, fstatSync, openSync, readSync } from "node:fs";
import { dollarCents } from "@taxfront/core/node";
// ../frontend/src/services/worksheetFile.ts
var worksheetYears = [
	2024,
	2025,
	2026,
	2027
];
function newWorksheet() {
	return {
		year: 2026,
		filingStatus: "single",
		nj: false,
		wages: "",
		otherIncome: "",
		qualifiedDividends: "",
		eligibleNetCapitalGain: "",
		preferentialConfirmed: false,
		netProfit: "",
		coveredWages: "",
		adjustments: "",
		deductionMode: "",
		enteredDeduction: "",
		standardConfirmed: false,
		njIncome: "",
		comparePayments: false,
		federalWithholding: "",
		estimatedPayments: ""
	};
}
var MAX_WORKSHEET_FILE_BYTES = 16384;
var format = "taxfront-worksheet";
var statuses = /* @__PURE__ */ new Set([
	"single",
	"married_filing_jointly",
	"married_filing_separately",
	"head_of_household",
	"qualifying_surviving_spouse"
]);
var v1MoneyFields = [
	"wages",
	"otherIncome",
	"netProfit",
	"coveredWages",
	"adjustments",
	"enteredDeduction",
	"njIncome",
	"federalWithholding",
	"estimatedPayments"
];
var moneyFields = [
	...v1MoneyFields,
	"qualifiedDividends",
	"eligibleNetCapitalGain"
];
var booleanFields = ["nj", "comparePayments"];
function record(value) {
	if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("Invalid worksheet file.");
	return value;
}
function exactKeys(value, keys) {
	if (Object.keys(value).length !== keys.length || keys.some((key) => !Object.prototype.hasOwnProperty.call(value, key))) throw new Error("Unexpected or missing worksheet fields.");
}
function validAmountFormat(amount) {
	const unsigned = amount.startsWith("-") ? amount.slice(1) : amount;
	if (/^\.\d{1,2}$/.test(unsigned)) return true;
	const [whole, fraction = "", ...extra] = unsigned.split(".");
	if (extra.length || !/^\d{0,2}$/.test(fraction)) return false;
	return /^\d+$/.test(whole) || /^\d{1,3}(,\d{3})+$/.test(whole);
}
function readSavedAmount(value, allowLoss) {
	if (typeof value !== "string" || value.length > 32) throw new Error("Invalid worksheet amount.");
	if (value === "") return value;
	if (!validAmountFormat(value)) throw new Error("Invalid worksheet amount.");
	const amount = value.split(",").join("");
	dollarCents(allowLoss && amount.startsWith("-") ? amount.slice(1) : amount);
	return value;
}
function validateInputs(value, version) {
	const input = record(value);
	const savedMoneyFields = version === 1 ? v1MoneyFields : moneyFields;
	exactKeys(input, [
		"year",
		"filingStatus",
		"deductionMode",
		...savedMoneyFields,
		...booleanFields
	]);
	const draft = newWorksheet();
	if (typeof input.year !== "number" || !worksheetYears.includes(input.year)) throw new Error("Unsupported worksheet tax year.");
	if (typeof input.filingStatus !== "string" || !statuses.has(input.filingStatus)) throw new Error("Invalid filing status.");
	if (input.deductionMode !== "" && input.deductionMode !== "standard" && input.deductionMode !== "entered") throw new Error("Invalid deduction choice.");
	draft.year = input.year;
	draft.filingStatus = input.filingStatus;
	draft.deductionMode = input.deductionMode;
	for (const key of booleanFields) {
		if (typeof input[key] !== "boolean") throw new Error("Invalid worksheet choice.");
		draft[key] = input[key];
	}
	for (const key of savedMoneyFields) draft[key] = readSavedAmount(input[key], key === "netProfit");
	return draft;
}
function encodeWorksheetFile(draft) {
	const inputs = {
		year: draft.year,
		filingStatus: draft.filingStatus,
		deductionMode: draft.deductionMode,
		nj: draft.nj,
		comparePayments: draft.comparePayments,
		wages: draft.wages,
		otherIncome: draft.otherIncome,
		netProfit: draft.netProfit,
		qualifiedDividends: draft.qualifiedDividends,
		eligibleNetCapitalGain: draft.eligibleNetCapitalGain,
		coveredWages: draft.coveredWages,
		adjustments: draft.adjustments,
		enteredDeduction: draft.enteredDeduction,
		njIncome: draft.njIncome,
		federalWithholding: draft.federalWithholding,
		estimatedPayments: draft.estimatedPayments
	};
	validateInputs(inputs, 2);
	return JSON.stringify({
		format,
		version: 2,
		inputs
	}, null, 2);
}
function decodeWorksheetFile(text) {
	if (new TextEncoder().encode(text).length > 16384) throw new Error("Worksheet file is too large.");
	const envelope = record(JSON.parse(text));
	exactKeys(envelope, [
		"format",
		"version",
		"inputs"
	]);
	if (envelope.format !== format || envelope.version !== 1 && envelope.version !== 2) throw new Error("Unsupported worksheet file format.");
	return validateInputs(envelope.inputs, envelope.version);
}
// src/files.mjs
function readLocal(path, limit) {
	const fd = openSync(path, "r");
	try {
		const info = fstatSync(fd);
		if (!info.isFile() || info.size > limit) throw new Error("Invalid file");
		const bytes = Buffer.alloc(limit + 1);
		let length = 0;
		while (length <= limit) {
			const count = readSync(fd, bytes, length, bytes.length - length, null);
			if (!count) break;
			length += count;
		}
		if (length > limit) throw new Error("Oversize file");
		return new TextDecoder("utf-8", { fatal: true }).decode(bytes.subarray(0, length));
	} finally {
		closeSync(fd);
	}
}
export { newWorksheet as a, encodeWorksheetFile as i, MAX_WORKSHEET_FILE_BYTES as n, worksheetYears as o, decodeWorksheetFile as r, readLocal as t };
