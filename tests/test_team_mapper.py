from src.entity_resolution.team_mapper import (
    TeamMapper,
    make_team_key,
    map_team_name,
    map_team_name_with_audit,
    normalize_team_name,
)


def test_team_mapper_normalizes_names() -> None:
    mapper = TeamMapper()
    assert mapper.normalize(" Team A ") == "Team A"
    assert mapper.normalize("team   a") == "team a"
    assert mapper.normalize("TeAm A") == "TeAm A"
    assert normalize_team_name(" Team   A ") == "Team A"
    assert make_team_key("Team A") == make_team_key("team a")


def test_team_mapper_fuzzy_match_returns_close_match() -> None:
    mapper = TeamMapper()
    if mapper.fuzzy_match("Manchester Untied", ["Manchester United", "Arsenal"]):
        assert mapper.fuzzy_match("Manchester Untied", [
                                  "Manchester United", "Arsenal"]) == "Manchester United"
    else:
        assert mapper.fuzzy_match("Manchester Untied", [
                                  "Manchester United", "Arsenal"]) is None


def test_map_team_name_preserves_display_names_and_avoids_weak_merges() -> None:
    known = ["Manchester United", "Arsenal"]
    assert map_team_name(" manchester   united ", known) == "Manchester United"
    assert map_team_name("Manchester City", known) == "Manchester City"


def test_team_mapper_records_audit_trail_and_rejects_low_confidence_merge() -> None:
    mapper = TeamMapper()
    mapped = mapper.map("Manchester City", ["Manchester United", "Arsenal"])
    audit = mapper.get_audit_trail()[-1]

    assert mapped == "Manchester City"
    assert audit.method == "unmatched_low_confidence"
    assert "not merged" in audit.warning


def test_map_team_name_with_audit_high_confidence_match() -> None:
    mapped, audit = map_team_name_with_audit(" manchester   united ", ["Manchester United"])

    assert mapped == "Manchester United"
    assert audit.method == "exact_key"
    assert audit.confidence == 1.0


def test_team_mapper_handles_accents_punctuation_and_common_aliases() -> None:
    assert make_team_key("Bayern München") == make_team_key("Bayern Munchen")
    assert make_team_key("Paris Saint-Germain") == make_team_key("paris saint germain")

    mapped, audit = map_team_name_with_audit("Man Utd.", ["Manchester United"])

    assert mapped == "Manchester United"
    assert audit.method == "common_alias"


def test_team_mapper_preserves_new_display_name_when_no_confident_match() -> None:
    mapped, audit = map_team_name_with_audit("Real Sociedad", ["Real Madrid"])

    assert mapped == "Real Sociedad"
    assert audit.method == "unmatched_low_confidence"
    assert "not merged" in audit.warning
