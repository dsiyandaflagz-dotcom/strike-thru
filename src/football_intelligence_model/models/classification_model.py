from __future__ import annotations

from dataclasses import dataclass
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import log_loss


@dataclass
class OutcomeModel:
    model: LogisticRegression | DummyClassifier
    feature_columns: list[str]
    class_order: list[int]

    def predict_proba(self, features: pd.DataFrame) -> pd.DataFrame:
        raw_probs = self.model.predict_proba(features[self.feature_columns])
        probs = pd.DataFrame(0.0, columns=["away_win", "draw", "home_win"], index=features.index)
        for idx, klass in enumerate(self.model.classes_):
            column = {0: "away_win", 1: "draw", 2: "home_win"}[int(klass)]
            probs[column] = raw_probs[:, idx]
        return probs[["home_win", "draw", "away_win"]]

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "OutcomeModel":
        self.model.fit(X[self.feature_columns], y)
        return self


def train_outcome_model(features: pd.DataFrame) -> OutcomeModel:
    training = features.dropna(subset=["home_elo_diff", "home_form_diff", "result"]).copy()
    X = training[["home_elo_diff", "home_form_diff"]]
    y = training["result"].astype(int)

    if len(set(y.tolist())) < 2:
        model = DummyClassifier(strategy="most_frequent")
        model.fit(X, y)
        return OutcomeModel(model=model, feature_columns=["home_elo_diff", "home_form_diff"], class_order=[0, 1, 2])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42)
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)
    try:
        log_loss(y_test, model.predict_proba(X_test))
    except ValueError:
        pass
    return OutcomeModel(model=model, feature_columns=["home_elo_diff", "home_form_diff"], class_order=[0, 1, 2])
