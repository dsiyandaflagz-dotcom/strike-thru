from src.dashboard.page_modules.home import render_home


class _FakeStreamlit:
    def __init__(self) -> None:
        self.messages = []

    def markdown(self, value, unsafe_allow_html=False):
        self.messages.append(str(value))

    def info(self, value):
        self.messages.append(str(value))

    def dataframe(self, value, use_container_width=False):
        self.messages.append(f"rows:{len(value)}")

    def columns(self, count):
        return [self for _ in range(count)]


def test_dashboard_empty_state_shows_onboarding_commands(tmp_path) -> None:
    fake = _FakeStreamlit()
    render_home(fake, {}, tmp_path / "missing.sqlite3", {})

    text = "\n".join(fake.messages)
    assert "No match data loaded yet." in text
    assert "python -m src.data_ingestion.load_matches_csv" in text


