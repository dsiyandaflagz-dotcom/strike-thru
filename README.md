# football_intelligence_model

`football_intelligence_model` is a free-data football intelligence system for explainable match probability prediction. It predicts probabilities, expected scorelines, and transparent reasons for model outputs. It does not predict certainties.

The project constitution is maintained in [reports/project_constitution.md](reports/project_constitution.md). That document is the source of truth for project rules, build order, validation principles, and phase gates.

## Core Purpose

The system is built to support:

- Pre-match prediction using only information available before kickoff.
- Live prediction later, using only information available up to the current match minute.
- Post-match review later, using completed-match data only for explanation, validation, and credit reports.

The first real deliverable is the MVP:

`CSV -> database -> team Elo -> rolling form -> feature table -> walk-forward backtest -> models -> prediction CLI -> dashboard`

Advanced football modules are future phases. They must not be faked into the MVP.

## Non-Negotiable Rules

- Free data only.
- No betting, gambling advice, odds scraping, wagering recommendations, or market-derived features.
- No data leakage.
- Pre-match features may only use information available before kickoff.
- Scores and final match statistics may exist as targets or post-match review data, never as pre-match features.
- API keys must come from environment variables. No hardcoded secrets.
- Missing data must use documented neutral defaults or explicit missingness indicators.
- The system must work with partial data.

## Dependencies

Required dependencies are listed in [requirements.txt](requirements.txt).

Optional future dependencies are not required for the MVP. If installed, they may be used behind safe fallbacks:

- `lightgbm`
- `xgboost`
- `catboost`
- `shap`
- `socceraction`
- `kloppy`

These optional packages must not be imported as hard requirements. The MVP must run without them.

## Data Source Registry

Data sources are registered in [configs/data_sources.yaml](configs/data_sources.yaml). Every source must track licence, provenance, and access method before it is used by ingestion code. Odds columns, bookmaker fields, wagering data, and provider prediction endpoints are forbidden before feature creation.

## Historical Data Goal

The long-run goal is to support at least 30 years of historical match data where realistically available. If that span is not available for a league, country, or competition, the system should use the largest reliable free dataset available and document the limitation.

## Training Principle

Training and evaluation must be chronological. The standard approach is walk-forward training: train on the past, validate on future matches, then advance the time window. Random splits are not the default for football prediction.

## Managerial-Change Learning

Manager changes are future model signals, not shortcuts. The system should eventually learn how teams change under new managers from historical outcomes after managerial transitions. It must not assume instant improvement or decline without data.

## Evo-Devo Boundary

Evo-Devo is a system-improvement layer only. It may guide how the project evolves, audits itself, and decides which modules should be promoted, revised, or retired. It is not a prediction model and must not directly alter match probabilities.

## MVP Command Order

```bash
python -m src.database.schema data/processed/football_intelligence.sqlite3
python -m src.data_ingestion.load_matches_csv --config configs/default.yaml
python -m src.ratings.elo_engine --config configs/default.yaml
python -m src.features.team_form --config configs/default.yaml
python -m src.features.build_feature_table --config configs/default.yaml
python -m src.models.train_result_model --config configs/default.yaml
python -m src.models.train_goal_model --config configs/default.yaml
python -m pytest
```

Dashboard command:

```bash
streamlit run src/football_intelligence_model/dashboard/app.py
```

## Expected CSV Format

Expected file: `data/raw/matches.csv`

Required columns:

- `date`
- `home_team`
- `away_team`
- `home_score`
- `away_score`
- `competition`
- `country`
- `neutral`

Optional columns:

- `season`
- `round`
- `city`
- `stadium`
- `home_coach`
- `away_coach`

## Current Phase Focus

Phase 1 and Phase 2 are the first real deliverables:

- Phase 1: data foundation, team mapping, database, Elo, rolling form, and model-ready feature table.
- Phase 2: walk-forward backtest, first result/goal models, prediction CLI, and Streamlit dashboard.

Future modules such as player chemistry, substitutions, news context, coach strategy, live prediction, post-match credit reports, and optional LLM explanation must remain documented future phases until validated data and tests exist.
