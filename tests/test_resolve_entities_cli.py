from src.cli.resolve_entities import resolve_entities
from src.database.schema import create_schema


def test_resolve_entities_cli_imports_and_handles_empty_database(tmp_path, monkeypatch) -> None:
    db_path = tmp_path / "football.sqlite3"
    create_schema(db_path)
    config = tmp_path / "config.yaml"
    config.write_text(f"database_path: {db_path.as_posix()}\n", encoding="utf-8")

    result = resolve_entities(str(config))

    assert result["team_audit_records"] == 0

