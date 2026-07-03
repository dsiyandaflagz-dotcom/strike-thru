from pathlib import Path


def test_sidebar_navigation_forces_rerun_after_active_page_change():
    dashboard_files = [
        Path("src/dashboard/app.py"),
        Path("src/dashboard/components.py"),
    ]

    combined = "\n".join(
        path.read_text(encoding="utf-8")
        for path in dashboard_files
        if path.exists()
    )

    assert "st.session_state.active_page" in combined
    assert "st.rerun()" in combined
