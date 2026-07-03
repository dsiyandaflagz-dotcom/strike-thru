from pathlib import Path


def test_dashboard_does_not_use_radio_or_checklist_navigation() -> None:
    source = Path("src/dashboard/app.py").read_text(encoding="utf-8")
    assert "sidebar.radio" not in source
    assert "st.radio" not in source
    assert "checklist" not in source.lower()

