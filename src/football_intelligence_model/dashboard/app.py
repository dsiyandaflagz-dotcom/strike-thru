from __future__ import annotations

import streamlit as st
import pandas as pd

from ..data_ingestion.csv_ingestion import load_matches_csv
from ..database.sqlite_store import write_matches_to_sqlite
from ..entity_resolution.team_normalizer import TeamNormalizer
from ..features.feature_table import build_feature_table
from ..models.classification_model import train_outcome_model
from ..models.goal_model import train_goal_model, predict_goal_expectations
from ..models.poisson_simulator import simulate_scoreline


st.set_page_config(page_title="Football Intelligence MVP", layout="wide")

st.title("Football Intelligence MVP")

uploaded_file = st.file_uploader("Upload a match CSV", type=["csv"])
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    st.write(df.head())
    write_matches_to_sqlite(df, "data/processed/matches.sqlite")
    feature_table = build_feature_table(df, TeamNormalizer())
    outcome_model = train_outcome_model(feature_table)
    goal_model, goal_features = train_goal_model(feature_table)
    home_goals, away_goals = predict_goal_expectations(
        feature_table, goal_model, goal_features)
    feature_table["home_goal_expectation"] = home_goals
    feature_table["away_goal_expectation"] = away_goals
    st.dataframe(feature_table.head())
    st.write(outcome_model.predict_proba(feature_table).head())
    st.write(simulate_scoreline(
        float(home_goals.iloc[-1]), float(away_goals.iloc[-1]))[:5])
