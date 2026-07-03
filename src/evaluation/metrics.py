from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix as sklearn_confusion_matrix,
    log_loss as sklearn_log_loss,
)


CLASS_LABELS = [0, 1, 2]


def accuracy(y_true: pd.Series | np.ndarray, y_pred: pd.Series | np.ndarray) -> float:
    return float(accuracy_score(y_true, y_pred))


def log_loss(y_true: pd.Series | np.ndarray, probabilities: np.ndarray) -> float:
    return float(sklearn_log_loss(y_true, probabilities, labels=CLASS_LABELS))


def brier_score(y_true: pd.Series | np.ndarray, probabilities: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=int)
    probs = np.asarray(probabilities, dtype=float)
    scores = []
    for idx, label in enumerate(CLASS_LABELS):
        scores.append(brier_score_loss((y == label).astype(int), probs[:, idx]))
    return float(np.mean(scores))


def confusion_matrix(y_true: pd.Series | np.ndarray, y_pred: pd.Series | np.ndarray) -> list[list[int]]:
    return sklearn_confusion_matrix(y_true, y_pred, labels=CLASS_LABELS).astype(int).tolist()


def calibration_table(
    y_true: pd.Series | np.ndarray,
    probabilities: np.ndarray,
    n_bins: int = 5,
) -> list[dict[str, float]]:
    y = np.asarray(y_true, dtype=int)
    probs = np.asarray(probabilities, dtype=float)
    rows: list[dict[str, float]] = []
    confidences = probs.max(axis=1)
    correct = (probs.argmax(axis=1) == y).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    for lower, upper in zip(bins[:-1], bins[1:]):
        mask = (confidences >= lower) & (confidences <= upper if upper == 1.0 else confidences < upper)
        if not mask.any():
            continue
        rows.append({
            "bin_lower": float(lower),
            "bin_upper": float(upper),
            "count": int(mask.sum()),
            "mean_confidence": float(confidences[mask].mean()),
            "accuracy": float(correct[mask].mean()),
        })
    return rows


def model_evaluation_summary(
    y_true: pd.Series | np.ndarray,
    probabilities: np.ndarray,
    model_name: str,
) -> dict[str, Any]:
    probs = np.asarray(probabilities, dtype=float)
    y_pred = probs.argmax(axis=1)
    return {
        "model_name": model_name,
        "accuracy": accuracy(y_true, y_pred),
        "log_loss": log_loss(y_true, probs),
        "brier_score": brier_score(y_true, probs),
        "confusion_matrix": confusion_matrix(y_true, y_pred),
        "calibration_table": calibration_table(y_true, probs),
    }
