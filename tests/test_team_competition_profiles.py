import pandas as pd

from src.evaluation.team_competition_profiles import team_competition_profiles
from src.evaluation.team_vs_context_profiles import team_vs_context_profiles


def test_team_competition_profiles() -> None:
    matches = pd.DataFrame([{"home_team": "A", "away_team": "B", "competition": "Cup", "country": "X"}])
    assert len(team_competition_profiles(matches)) == 2
    assert len(team_vs_context_profiles(matches, "country")) == 2

