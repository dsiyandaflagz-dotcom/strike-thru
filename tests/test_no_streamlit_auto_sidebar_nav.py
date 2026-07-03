from pathlib import Path


def test_dashboard_does_not_use_streamlit_reserved_pages_folder():
    assert not Path("src/dashboard/pages").exists()
    assert Path("src/dashboard/page_modules").exists()


def test_dashboard_imports_use_page_modules_not_pages():
    py_files = list(Path("src").rglob("*.py")) + list(Path("tests").rglob("*.py"))
    offenders = []

    for path in py_files:
        text = path.read_text(encoding="utf-8")
        if "src.dashboard.pages." in text:
            offenders.append(str(path))

    assert offenders == []
