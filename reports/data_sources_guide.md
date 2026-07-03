# Data Sources Guide

This project uses free and lawful football data only. Every source must have a
known access method, licence note, provenance note, trust tier, and downstream
use before ingestion.

## MVP Sources

- `local_csv`: local historical match results in `data/raw/matches.csv`.
- `football_data_co_uk`: manually supplied CSVs for historical results and safe
  match statistics. Market, bookmaker, and provider-prediction columns are
  dropped before processing.
- `datahub_football`: manual historical results and safe statistics. Provenance
  must be recorded because some datasets may derive from other sources.
- `engsoccerdata`: manual deep historical result exports for long-term Elo
  baselines, subject to licence obligations.

## Future Sources

- `statsbomb_open_data` and `wyscout_public_data`: future event and lineup data
  where locally available and permitted.
- `football_data_org_api` and `api_football`: official APIs only, with
  environment-variable keys, caching, and rate-limit protection.
- `manual_news`: manually saved or otherwise allowed text sources. No paywall
  bypass or unsafe scraping is allowed.

## Blocked Data

The project blocks odds, bookmaker fields, market fields, Asian handicap,
over/under, closing-price fields, provider prediction endpoints, unsafe scraped
data, and paywalled data without permission.

These fields are not prediction features and must not be written to
`feature_rows` or displayed in the dashboard.

## Trust Tiers

- `tier_1_core_results`: result-history sources used for MVP baselines.
- `tier_2_match_statistics`: safe match statistics where licence allows.
- `tier_3_event_and_lineup_data`: later event, lineup, and positioning sources.
- `tier_4_live_api_data`: official API/live sources.
- `tier_5_proxy_or_experimental`: proxy data that must not drive production
  player ratings without validation and promotion approval.
- `forbidden_data`: blocked by project rules.

## API Policy

Official API clients import without keys, but requests require environment
variables:

- `FOOTBALL_DATA_ORG_API_KEY`
- `API_FOOTBALL_API_KEY`

API-Football endpoints containing `odds`, `bookmakers`, `predictions`, or
betting-related terms are rejected before any request is made.

