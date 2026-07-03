# Walk-Forward Training Notes

Walk-forward training replays historical matches as if time is moving forward.
For each match, the system must build features from previous data, save a
prediction, then reveal the result and update state.

Core order:

1. Sort matches by date and kickoff time where available.
2. Build pre-match state using only earlier matches.
3. Generate probability predictions.
4. Save the prediction to `walk_forward_predictions`.
5. Reveal the actual result.
6. Score prediction error.
7. Update Elo, rolling form, manager-change state, calibration history, and
   error memory.
8. Continue to the next match.

The preferred target is 30+ years of data where available. If a source has less
history, the backtest uses as much history as was realistically available before
each prediction date.

Manager-change features must use only manager and team information available
before the match. For a manager's third game, only the first two matches under
that manager may inform the feature row. End-of-season outcomes must not be used
for mid-season predictions.

The current MVP uses an Elo-baseline probability generator inside the
walk-forward loop. Later trained models may replace that predictor only if they
honor the same chronological save-before-update contract.

