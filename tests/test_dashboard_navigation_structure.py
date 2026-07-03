from src.dashboard.app import PAGE_REGISTRY, PAGES


def test_sidebar_has_only_final_top_level_pages() -> None:
    assert PAGES == [
        "Home",
        "Predict",
        "Team Explorer",
        "Competition Explorer",
        "Evaluation Lab",
        "Data & Sources",
        "System Health",
    ]
    assert [page["page_id"] for page in PAGE_REGISTRY] == [
        "home",
        "predict",
        "team_explorer",
        "competition_explorer",
        "evaluation_lab",
        "data_sources",
        "system_health",
    ]
    assert all(page["visibility"] == "visible" for page in PAGE_REGISTRY)

