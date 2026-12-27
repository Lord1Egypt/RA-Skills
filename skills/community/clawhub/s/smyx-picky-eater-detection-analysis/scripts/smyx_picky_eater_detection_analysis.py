"""Compare consumption of repeatedly offered foods using actual weights."""
from collections import defaultdict

from skills.video_review_runtime.scripts.measurements import bounded, main, records


def food_label(text):
    if not 0 < len(text) <= 64 or not text.isprintable():
        raise ValueError("Use a short printable food label.")
    return text


def summarize(path):
    grams = bounded(0, 1e6)
    rows = records(path, {"food": food_label, "offered_g": grams, "leftover_g": grams, "spilled_g": grams},
                   numeric_only=False)
    grouped = defaultdict(list)
    for food, offered, leftover, spilled in rows:
        amount = offered - leftover - spilled
        if offered <= 0 or amount < -1e-8:
            raise ValueError("Offered mass must be positive and cover leftover and spilled mass.")
        grouped[food].append((offered, max(0.0, amount)))
    result = []
    for food, weights in grouped.items():
        offered = sum(total for total, _ in weights)
        consumed = sum(ate for _, ate in weights)
        result.append({"food": food, "offerings": len(weights), "consumed_g": round(consumed, 6),
                       "consumed_pct_by_mass": round(100 * consumed / offered, 3)})
    result.sort(key=lambda row: (-row["consumed_pct_by_mass"], row["food"]))
    return {"food_comparison": result}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-picky-eater-detection-analysis", lambda: main('Weighed pet food comparison', summarize)))
