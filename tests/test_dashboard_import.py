from pathlib import Path

import yaml

from src.dashboard import app


class _FakeTab:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeSidebar:
    def __init__(self, owner) -> None:
        self.owner = owner
        self.buttons: list[str] = []
        self.images: list[str] = []

    def image(self, path, width=None) -> None:
        self.images.append(str(path))

    def button(self, label, key=None, **kwargs):
        self.buttons.append(label)
        return False

    def toggle(self, label, value=False):
        return value

    def markdown(self, value, unsafe_allow_html=False) -> None:
        self.owner.messages.append(("sidebar_markdown", value))

    def write(self, value) -> None:
        self.owner.messages.append(("sidebar_write", value))


class _FakeStreamlit:
    def __init__(self) -> None:
        self.messages: list[tuple[str, object]] = []
        self.session_state: dict[str, object] = {}
        self.sidebar = _FakeSidebar(self)

    def set_page_config(self, *args, **kwargs) -> None:
        return None

    def markdown(self, value, unsafe_allow_html=False) -> None:
        self.messages.append(("markdown", value))

    def write(self, value) -> None:
        self.messages.append(("write", value))

    def warning(self, value) -> None:
        self.messages.append(("warning", value))

    def info(self, value) -> None:
        self.messages.append(("info", value))

    def error(self, value) -> None:
        self.messages.append(("error", value))

    def dataframe(self, value, use_container_width=False) -> None:
        self.messages.append(("dataframe", len(value)))

    def selectbox(self, label, options, index=0):
        self.messages.append(("selectbox", label))
        return options[index]

    def checkbox(self, label, value=False):
        self.messages.append(("checkbox", label))
        return value

    def date_input(self, label, value=None):
        self.messages.append(("date_input", label))
        return value

    def columns(self, count):
        return [self for _ in range(count)]

    def tabs(self, names):
        self.messages.append(("tabs", list(names)))
        return [_FakeTab() for _ in names]


def test_dashboard_imports_and_declares_pages() -> None:
    assert app.PAGES == [
        "Home",
        "Predict",
        "Team Explorer",
        "Competition Explorer",
        "Evaluation Lab",
        "Data & Sources",
        "System Health",
    ]
    assert len(app.PAGE_REGISTRY) == 7


def test_dashboard_pages_render_with_missing_data(tmp_path: Path) -> None:
    db_path = tmp_path / "football_intelligence.sqlite3"
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        yaml.safe_dump({
            "database_path": str(db_path),
            "models_dir": str(tmp_path / "models"),
            "reports_dir": str(tmp_path / "reports"),
        }),
        encoding="utf-8",
    )
    config = app.load_config(config_path)
    config["_config_path"] = str(config_path)
    tables = app.read_dashboard_tables(db_path) if hasattr(app, "read_dashboard_tables") else __import__("src.dashboard.services", fromlist=["read_dashboard_tables"]).read_dashboard_tables(db_path)
    fake = _FakeStreamlit()

    for page in app.PAGE_IDS:
        app.render_page(page, fake, config, db_path, tables)

    warnings = [message for kind, message in fake.messages if kind == "warning"]
    assert warnings
    assert all("odds" not in str(message).lower() for message in warnings)


def test_sidebar_labels_do_not_repeat_icon_words() -> None:
    from src.dashboard.components import render_sidebar

    fake = _FakeStreamlit()
    config = {"branding": {"show_branding_logo": False}}
    active = render_sidebar(fake, config, app.get_page_registry())

    assert active == "home"
    button_text = " ".join(fake.sidebar.buttons)
    assert "Home Home" not in button_text
    assert "Target Predict" not in button_text
    assert "Shield Team Explorer" not in button_text
    assert any("strike-nav-active" in str(message) for kind, message in fake.messages if kind == "sidebar_markdown")
