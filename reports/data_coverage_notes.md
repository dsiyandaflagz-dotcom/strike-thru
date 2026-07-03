# Data Coverage Notes

This file records known data coverage limits for `football_intelligence_model`.

Current MVP coverage:

- Local sample match CSV is available at `data/raw/sample_matches.csv`.
- Historical coverage is intentionally minimal in the sample dataset.
- Advanced data such as player tracking, event timelines, injuries, news extraction, player value, positioning, and chemistry is not available yet.

Policy:

- Missing advanced data must produce warnings or neutral defaults, not invented features.
- Data sources must be free, lawful, and documented in `configs/data_sources.yaml`.
- Any future official API integration must use environment variables for keys, caching, and rate-limit protection.
- Odds columns, bookmaker fields, wagering data, and provider prediction endpoints are blocked before feature creation.
