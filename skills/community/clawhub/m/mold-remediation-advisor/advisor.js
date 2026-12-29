/**
 * Mold Remediation Advisor — Homeowner Quote Comparison & Scope Rubric
 *
 * Compares written mold remediation quotes against key scope benchmarks
 * (moisture-source identification, containment/HEPA, moisture-meter cut line,
 * written scope before work, and conflict-of-interest separation between testing and removal).
 *
 * General informational guidance only; no health claims or insurance coverage promises.
 */

const SCOPE_CHECKS = [
  { key: "writtenScope", label: "Written scope and price provided before work starts", weight: 20 },
  { key: "moistureSourcePlan", label: "Identifies or verifies moisture source to stop recurrence", weight: 20 },
  { key: "containmentHepa", label: "Includes containment and HEPA filtration where needed", weight: 20 },
  { key: "moistureMeterCutLine", label: "Uses moisture readings to set drywall/material cut lines", weight: 15 },
  { key: "materialDisposal", label: "Includes bagged disposal of removed wet porous materials", weight: 10 },
  { key: "independentTestingOption", label: "Separates mold removal from paid testing/clearance (avoids conflict of interest)", weight: 15 },
];

function evaluateQuote(quote) {
  if (!quote || typeof quote.vendor !== "string" || !quote.vendor.trim()) {
    throw new TypeError("quote.vendor is required");
  }
  const priceUsd = Number(quote.priceUsd);
  if (!Number.isFinite(priceUsd) || priceUsd <= 0) {
    throw new RangeError("quote.priceUsd must be a positive number");
  }

  let completenessScore = 0;
  const missingItems = [];
  const redFlags = [];

  for (const check of SCOPE_CHECKS) {
    if (quote[check.key]) {
      completenessScore += check.weight;
    } else {
      missingItems.push(check.label);
    }
  }

  if (quote.bleachOnlyOrPaintOver) {
    completenessScore = Math.max(0, completenessScore - 30);
    redFlags.push("Proposes surface spraying/bleaching or painting over wet porous materials instead of removing wet drywall.");
  }
  if (quote.pressureSameDaySign) {
    redFlags.push("Uses high-pressure same-day signing tactics before providing a written scope.");
  }
  if (!quote.moistureSourcePlan) {
    redFlags.push("Does not address the underlying water or humidity source — mold is likely to return.");
  }

  return {
    vendor: quote.vendor.trim(),
    priceUsd,
    completenessScore,
    rating:
      completenessScore >= 85 && redFlags.length === 0
        ? "Strong"
        : completenessScore >= 60
        ? "Needs Clarification"
        : "Weak / Incomplete",
    missingItems,
    redFlags,
  };
}

function compareQuotes(quotes) {
  if (!Array.isArray(quotes) || quotes.length === 0) {
    throw new TypeError("quotes must be a non-empty array");
  }
  const evaluated = quotes.map(evaluateQuote).sort((a, b) => {
    if (b.completenessScore !== a.completenessScore) return b.completenessScore - a.completenessScore;
    return a.priceUsd - b.priceUsd;
  });

  const prices = evaluated.map((q) => q.priceUsd);
  const minPrice = Math.min(...prices);
  const maxPrice = Math.max(...prices);

  return {
    estimated: true,
    quoteCount: evaluated.length,
    priceSpreadUsd: maxPrice - minPrice,
    rankedQuotes: evaluated,
    topRecommendation: evaluated[0].vendor,
    questionsToAsk: Array.from(new Set(evaluated.flatMap((q) => q.missingItems))).slice(0, 6),
    disclaimer:
      "General consumer guidance for comparing written remediation scopes. Makes no health claims or insurance coverage promises and is not a substitute for a professional inspection.",
  };
}

module.exports = { SCOPE_CHECKS, evaluateQuote, compareQuotes };
