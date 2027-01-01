// Masks emails, links, phone numbers and common secret tokens in report output when --redact is on.
// It is a pattern mask for sharing reports, not a complete anonymiser: names and free-form details still need a human check.

const RULES = [
  [/\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi, "[email]"],
  [/\b(?:sk|pk|rk)-[A-Za-z0-9_-]{12,}\b/g, "[secret]"],
  [/\bgh[pousr]_[A-Za-z0-9]{20,}\b/g, "[secret]"],
  [/\bgithub_pat_[A-Za-z0-9_]{20,}\b/g, "[secret]"],
  [/\bAKIA[0-9A-Z]{16}\b/g, "[secret]"],
  [/\bxox[baprs]-[A-Za-z0-9-]{10,}\b/g, "[secret]"],
  [/\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b/g, "[secret]"],
  [/(?:https?:\/\/|www\.)[^\s<>"')\]]+/gi, "[link]"],
  [/\+\d{1,3}[\s.-]?(?:\(?\d{1,4}\)?[\s.-]?){2,5}\d{2,4}\b/g, "[phone]"],
  [/\b0\d{2,3}[\s-]?\d{3,4}[\s-]?\d{3,4}\b/g, "[phone]"],
  [/\(\d{3}\)\s?\d{3}-\d{4}\b/g, "[phone]"],
];

/**
 * Mask emails, links, phone numbers and common secret token shapes in a report string.
 * @param {string} text
 * @returns {string}
 */
export function redactText(text) {
  let out = String(text);
  for (const [pattern, replacement] of RULES) out = out.replace(pattern, replacement);
  return out;
}

/**
 * Recursively mask string values in a JSON-like report object without changing its shape.
 * @template T
 * @param {T} value
 * @returns {T}
 */
export function redactValue(value) {
  if (typeof value === "string") return redactText(value);
  if (Array.isArray(value)) return value.map(redactValue);
  if (value && typeof value === "object") return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, redactValue(item)]));
  return value;
}
