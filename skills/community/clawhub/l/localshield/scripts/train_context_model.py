"""Train and export the reproducible LocalShield context-risk classifier."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from text_features import extract_text_features


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent


def _configure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


def load_dataset(path: Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows or any(row.get("label") not in {0, 1} for row in rows):
        raise ValueError("Training data must contain binary label values.")
    return rows


def sigmoid(value: float) -> float:
    value = max(-40.0, min(40.0, value))
    return 1.0 / (1.0 + math.exp(-value))


def metrics(labels: list[int], predictions: list[int]) -> dict[str, float]:
    tp = sum(1 for y, p in zip(labels, predictions) if y == p == 1)
    tn = sum(1 for y, p in zip(labels, predictions) if y == p == 0)
    fp = sum(1 for y, p in zip(labels, predictions) if y == 0 and p == 1)
    fn = sum(1 for y, p in zip(labels, predictions) if y == 1 and p == 0)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    return {
        "accuracy": round((tp + tn) / max(1, len(labels)), 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(2 * precision * recall / max(1e-9, precision + recall), 4),
    }


def train(rows: list[dict[str, Any]], max_features: int = 2000) -> dict[str, Any]:
    train_rows = [row for index, row in enumerate(rows) if index % 5 != 0]
    eval_rows = [row for index, row in enumerate(rows) if index % 5 == 0]
    document_frequency: Counter[str] = Counter()
    for row in train_rows:
        document_frequency.update(extract_text_features(str(row["text"])))
    vocabulary = [
        feature for feature, count in sorted(document_frequency.items(), key=lambda item: (-item[1], item[0]))
        if count >= 1
    ][:max_features]
    feature_index = {feature: index for index, feature in enumerate(vocabulary)}
    encoded: list[tuple[list[int], int]] = []
    for row in train_rows:
        active = sorted(feature_index[feature] for feature in extract_text_features(str(row["text"])) if feature in feature_index)
        encoded.append((active, int(row["label"])))

    weights = [0.0] * len(vocabulary)
    bias = 0.0
    l2 = 0.008
    for epoch in range(800):
        grad_w = [0.0] * len(weights)
        grad_b = 0.0
        for active, label in encoded:
            probability = sigmoid(bias + sum(weights[index] for index in active))
            error = probability - label
            grad_b += error
            for index in active:
                grad_w[index] += error
        learning_rate = 0.28 / (1.0 + epoch / 180.0)
        count = max(1, len(encoded))
        bias -= learning_rate * grad_b / count
        for index in range(len(weights)):
            weights[index] -= learning_rate * (grad_w[index] / count + l2 * weights[index])

    labels: list[int] = []
    predictions: list[int] = []
    for row in eval_rows:
        active = extract_text_features(str(row["text"]))
        score = bias + sum(weights[index] for feature, index in feature_index.items() if feature in active)
        labels.append(int(row["label"]))
        predictions.append(1 if sigmoid(score) >= 0.5 else 0)

    exported_weights = {
        feature: round(weights[index], 8)
        for feature, index in feature_index.items()
        if abs(weights[index]) >= 0.005
    }
    return {
        "name": "localshield-context-risk-v2",
        "version": "2.0",
        "model_type": "trained_binary_logistic_regression",
        "feature_schema": "word-char-ngram-v1",
        "description": "基于合成企业出站样本训练的本地二分类模型，用于补充确定性敏感信息规则。",
        "bias": round(bias, 8),
        "scale": 1.0,
        "medium_threshold": 0.60,
        "high_threshold": 0.80,
        "weights": exported_weights,
        "training": {
            "dataset": "data/context_risk_train.jsonl",
            "algorithm": "binary logistic regression with L2 regularization",
            "feature_schema": "word-char-ngram-v1",
            "seed": 0,
            "train_samples": len(train_rows),
            "eval_samples": len(eval_rows),
            "eval_metrics": metrics(labels, predictions),
            "limitations": "Synthetic competition baseline; deterministic rules remain authoritative for credentials and regulated identifiers.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Train LocalShield context model")
    parser.add_argument("--dataset", default=str(SKILL_ROOT / "data" / "context_risk_train.jsonl"))
    parser.add_argument("--output", default=str(SKILL_ROOT / "models" / "context-risk-v2.json"))
    parser.add_argument("--check", action="store_true", help="Fail when the checked-in model differs from a reproducible rebuild")
    args = parser.parse_args()
    payload = train(load_dataset(Path(args.dataset)))
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    output = Path(args.output)
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != rendered:
            print("Model artifact differs from a reproducible rebuild.", file=sys.stderr)
            return 1
        print(json.dumps(payload["training"], ensure_ascii=False, indent=2))
        return 0
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(json.dumps(payload["training"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    _configure_streams()
    raise SystemExit(main())
