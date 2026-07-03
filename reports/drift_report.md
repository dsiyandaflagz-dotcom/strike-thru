# Drift Report

## Warnings
- small_sample_drift_estimates_are_diagnostic_only

## Drift Metrics

### goals_drift
{
  "delta": -3.0,
  "first_period_mean": 3.0,
  "first_period_rows": 1,
  "second_period_mean": 0.0,
  "second_period_rows": 1
}
### draw_rate_drift
{
  "delta": 1.0,
  "first_period_mean": 0.0,
  "first_period_rows": 1,
  "second_period_mean": 1.0,
  "second_period_rows": 1
}
### home_advantage_drift
{
  "delta": -1.0,
  "first_period_mean": 1.0,
  "first_period_rows": 1,
  "second_period_mean": 0.0,
  "second_period_rows": 1
}
### confidence_drift
{
  "delta": -0.025984542097510388,
  "first_period_mean": 0.43326902221713903,
  "first_period_rows": 1,
  "second_period_mean": 0.40728448011962864,
  "second_period_rows": 1
}
### calibration_drift
{
  "delta": 0.9740154579024896,
  "first_period_mean": -0.566730977782861,
  "first_period_rows": 1,
  "second_period_mean": 0.40728448011962864,
  "second_period_rows": 1
}
### missing_data_drift
{
  "delta": 0.0,
  "first_period_mean": 1.0,
  "first_period_rows": 1,
  "second_period_mean": 1.0,
  "second_period_rows": 1
}
### manager_change_effect_drift
{
  "delta": 0.5,
  "first_period_mean": 0.0,
  "first_period_rows": 2,
  "second_period_mean": 0.5,
  "second_period_rows": 2
}

## Future Feeds

{
  "evo_dev_feedback": {
    "enabled": false,
    "note": "Drift signals can guide future system-improvement candidates; no mutation is performed here."
  },
  "model_registry_feed": {
    "metrics_available": true,
    "recommended_fields": [
      "data_coverage",
      "calibration_error"
    ]
  }
}
