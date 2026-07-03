import pandas as pd

from src.player_chemistry.pass_networks import get_pass_network_placeholder
from src.player_chemistry.player_profiles import get_player_profile_placeholder
from src.player_chemistry.chemistry_features import get_chemistry_placeholder
from src.sequence_credit.possession_chains import get_possession_chain_placeholder
from src.sequence_credit.chance_chain_credit import get_chance_chain_credit_placeholder
from src.substitutions.substitution_features import get_substitution_features_placeholder
from src.substitutions.substitution_impact import get_substitution_impact_placeholder
from src.substitutions.substitution_strategy import get_substitution_strategy_placeholder
from src.news_context.news_features import get_news_features_placeholder
from src.coach_strategy.coach_profiles import get_coach_profile_placeholder
from src.credit_engine.credit_scores import get_credit_scores_placeholder
from src.credit_engine.match_report import get_match_report_placeholder


def test_placeholder_modules_import_and_return_safe_output() -> None:
    assert isinstance(get_pass_network_placeholder(), pd.DataFrame)
    assert isinstance(get_player_profile_placeholder(), pd.DataFrame)
    assert isinstance(get_chemistry_placeholder(), pd.DataFrame)
    assert isinstance(get_possession_chain_placeholder(), pd.DataFrame)
    assert isinstance(get_chance_chain_credit_placeholder(), pd.DataFrame)
    assert isinstance(get_substitution_features_placeholder(), pd.DataFrame)
    assert isinstance(get_substitution_impact_placeholder(), pd.DataFrame)
    assert isinstance(get_substitution_strategy_placeholder(), pd.DataFrame)
    assert isinstance(get_news_features_placeholder(), pd.DataFrame)
    assert isinstance(get_coach_profile_placeholder(), pd.DataFrame)
    assert isinstance(get_credit_scores_placeholder(), pd.DataFrame)
    assert isinstance(get_match_report_placeholder(), pd.DataFrame)
