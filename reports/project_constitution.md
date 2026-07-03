# football_intelligence_model Project Constitution

This constitution defines the purpose, constraints, validation philosophy, and build order for `football_intelligence_model`.

## 1. Project Purpose

`football_intelligence_model` is a free-data football intelligence system. Its purpose is to produce explainable match outcome probabilities, expected scorelines, and transparent reasons for why teams are favoured or disadvantaged.

The system predicts probabilities, not certainties. Football contains uncertainty, randomness, injuries, tactical shifts, weather, refereeing effects, and human decisions. The project must express uncertainty honestly rather than pretending to know the future.

## 2. Data And Safety Rules

### Free-Data-Only Rule

The project may use free, lawful, and accessible data sources only. Data provenance should be documented wherever possible.

### No Betting, No Odds, No Gambling Rule

The project is not a betting system. It must not scrape odds, use odds as features, provide gambling advice, recommend wagers, or optimize for betting markets.

### No-Leakage Rule

No feature may use information that was unavailable at the prediction time.

For pre-match mode, only information known before kickoff may be used. Final scores, xG, shots, cards, possession, substitutions, event data, and completed-match statistics may only be targets or post-match analysis inputs.

For live mode, only information available up to the current match minute may be used.

For post-match mode, completed-match data may be used for review, explanation, evaluation, and credit reports, but never retroactively as pre-match features.

## 3. Prediction Modes

### Pre-Match Mode

Pre-match mode is the MVP priority. It uses historical match results, team Elo, rolling form, venue context, competition context, and other confirmed pre-kickoff signals added in later phases.

### Live Mode

Live mode is future work. It may update probabilities during a match using only elapsed-match information available at that minute. Live mode must preserve a timestamped audit trail.

### Post-Match Mode

Post-match mode is future work. It explains what happened, evaluates model predictions, and produces credit reports. It may use completed-match data because it is not pretending to be pre-match information.

## 4. Historical Data Goal

The long-run goal is to support 30 or more years of historical football data. If 30 years is not realistically available for a competition, the project should use as much reliable free data as possible and document the coverage gap.

Data coverage should be explicit. A model trained on 8 seasons must not imply it learned from 30 years.

## 5. Chronological Walk-Forward Training Principle

Football prediction must be evaluated chronologically. The standard validation method is walk-forward training:

1. Train on matches before a cutoff date.
2. Predict matches after the cutoff date.
3. Record performance.
4. Move the cutoff forward.
5. Repeat across multiple time windows.

Random train/test splits are not the default because they can mix future information into past training context. They may be used only for narrow debugging, never as the primary validation claim.

## 6. Managerial-Change Learning Principle

Managerial changes matter, but they must be learned from historical evidence. The system may eventually model:

- team performance before and after a manager change
- time since manager appointment
- manager-team fit over time
- tactical consistency or volatility after transition

The system must not hardcode assumptions such as "new manager equals improvement" or "manager change equals instability" unless historical data supports the effect.

Managerial-change learning belongs in a future phase after the MVP has a stable chronological backtest.

## 7. Missing-Data Policy

The system must work with partial data.

Missing values must be handled by:

- neutral defaults where mathematically sensible
- explicit missingness indicators where useful
- data coverage scores
- clear warnings in reports

The system must not fabricate advanced analytics. If lineup, injury, event, or player-chemistry data is missing, the model should proceed without those features and mark the limitation.

## 8. Data-Source Policy

Allowed sources must be:

- free
- lawful to access
- documented
- reproducible where possible
- stable enough for repeatable ingestion

Forbidden data-source behavior:

- odds scraping
- paywalled data circumvention
- hidden or hardcoded API keys
- undocumented manual data injection that affects model claims

## 9. Evo-Devo System-Improvement Layer

Evo-Devo is a project evolution framework, not a football predictor.

It may help the system:

- decide which modules should be promoted from experimental to stable
- compare architectures
- audit model drift
- improve validation discipline
- manage phase gates
- document why a module changed

It must not directly change match probabilities, override model outputs, or act as a hidden prediction layer.

## 10. Seven Evo-Devo Rules

### 1. Network Topology

System behavior comes from interactions among modules, data, validation, and user workflows. Improvements must consider how a change affects the whole prediction network, not only one file or metric.

### 2. Multi-Dimensional Inheritance

The project inherits knowledge through code, data schemas, tests, reports, configurations, documentation, and learned model artifacts. All inheritance paths must remain auditable.

### 3. Reciprocal Causation

Modules shape each other. Better data changes models; model failures expose data issues; validation changes feature design. The system should learn from these feedback loops without hiding them.

### 4. Biological Relativity

No single layer is automatically privileged. Data quality, feature logic, model behavior, explanations, and validation can each be the source of improvement or failure.

### 5. Plasticity-Led Evolution

The system may first support flexible experimental modules, but only stable, tested, explainable modules move into production paths.

### 6. Genomic Responsiveness

The project should respond to evidence. Repeated validation failures should trigger changes to feature design, model selection, or data ingestion, but only through documented updates.

### 7. Holobiont / Unit Rule

The unit of improvement is the whole football intelligence system: data, code, models, validation, explanations, and user interface. A module is not successful if it improves one metric while damaging trust, leakage safety, or reproducibility.

## 11. Validation Strategy Overview

Validation must include:

- unit tests for schema, ingestion, features, and no-leakage rules
- chronological train/test splits
- walk-forward backtests
- accuracy, log loss, Brier score, calibration, and confusion matrices
- model comparison against simple baselines
- data coverage reporting
- saved evaluation reports

Probability calibration matters. A model that says 70 percent should be correct approximately 70 percent of the time over comparable samples.

## 12. Locked Final Test Set Principle

A final holdout period must be locked before major tuning. It should be used rarely and only for final confirmation after development decisions are made.

The final test set must not be used repeatedly for feature selection, parameter tuning, or model shopping.

## 13. Phase Gates

Every phase must pass its tests and acceptance checks before the next phase becomes active.

Phase gates require:

- no known leakage
- reproducible commands
- passing tests
- documented data assumptions
- saved outputs where applicable
- clear distinction between MVP functionality and future placeholders

## 14. Phase 1: First Real Deliverable

Phase 1 is the data and feature foundation.

Deliverables:

- project scaffold
- config and README
- SQLite schema
- CSV loader
- team mapper
- Custom Football Elo v1
- rolling team form
- model-ready feature table
- no-leakage tests

Phase 1 is not complete until the pipeline can produce a feature table from CSV data without post-match leakage.

## 15. Phase 2: First Prediction Deliverable

Phase 2 is the first usable prediction MVP.

Deliverables:

- walk-forward backtest
- result model
- goal models
- Poisson score model
- calibration report
- prediction CLI
- Streamlit dashboard
- saved model artifacts
- saved evaluation reports

Phase 2 is not complete until a user can run the command sequence and receive a pre-match prediction with probabilities, expected goals, likely scoreline, and a basic explanation.

## 16. Future Phases

Future phases may include:

- live prediction
- event data
- player chemistry
- substitution impact
- coach strategy
- news and injury signal processing
- post-match credit engine
- optional LLM explanation layer
- Evo-Devo system-improvement reports

These modules must remain future phases until free data, leakage rules, tests, and validation evidence are ready.

## 17. Project Build Order

1. Project scaffold, configs, README, and constitution.
2. Database schema, helpers, team mapper, and CSV loader.
3. Custom Football Elo v1.
4. Rolling form features without leakage.
5. Pre-match feature table.
6. Result model, goal model, Poisson score model, and calibration.
7. Walk-forward backtest.
8. Prediction CLI.
9. Streamlit dashboard.
10. Post-match credit reports.
11. Live prediction.
12. Player, lineup, substitution, coach, and news modules.
13. Optional LLM explanation layer.
14. Evo-Devo system-improvement layer.
15. Final hardening.

## 18. Final Run Command Order

```bash
python -m src.database.schema data/processed/football_intelligence.sqlite3
python -m src.data_ingestion.load_matches_csv --config configs/default.yaml
python -m src.ratings.elo_engine --config configs/default.yaml
python -m src.features.team_form --config configs/default.yaml
python -m src.features.build_feature_table --config configs/default.yaml
python -m src.models.train_result_model --config configs/default.yaml
python -m src.models.train_goal_model --config configs/default.yaml
python -m pytest
streamlit run src/football_intelligence_model/dashboard/app.py
```

When later phases exist, walk-forward backtest and prediction CLI commands must be inserted before the dashboard command.
