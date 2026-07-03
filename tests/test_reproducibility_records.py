from src.database.db import read_table
from src.evo_dev.mutation import create_candidate_genome
from src.evo_dev.reproducibility import (
    build_reproducibility_record,
    read_reproducibility_record,
    reconstruct_candidate,
    save_reproducibility_record,
    stable_hash,
    write_reproducibility_record,
)
from src.evo_dev.system_genome import default_system_genome


def test_reproducibility_record_saves_seed_config_and_expression_trace() -> None:
    parent = default_system_genome()
    mutation = create_candidate_genome(parent, "candidate", ["elo_k_factor"])
    record = build_reproducibility_record(
        candidate_id="candidate_repro",
        parent_genome=parent,
        candidate_genome=mutation.genome,
        random_seed=123,
        config={"optimizer": "evo_dev_delayed_bo"},
    )

    assert record.random_seed == 123
    assert record.config["optimizer"] == "evo_dev_delayed_bo"
    assert record.code_version_metadata["python_version"]
    assert record.expression_trace["evo_dev_may_predict_matches_directly"] is False
    assert record.candidate_config_hash


def test_candidate_can_be_reconstructed_from_metadata() -> None:
    parent = default_system_genome()
    mutation = create_candidate_genome(parent, "candidate", ["home_advantage"])
    record = build_reproducibility_record(
        candidate_id="candidate_reconstruct",
        parent_genome=parent,
        candidate_genome=mutation.genome,
        random_seed=42,
    )

    reconstructed = reconstruct_candidate(record)

    assert reconstructed["candidate_id"] == "candidate_reconstruct"
    assert reconstructed["candidate_config_hash"] == record.candidate_config_hash
    assert reconstructed["candidate_genome"]["team_elo_settings"]["home_advantage"] != parent.team_elo_settings["home_advantage"]
    assert reconstructed["candidate_system"]["prediction_layer"] == "model_pipeline"


def test_reproducibility_record_round_trips_file_and_database(tmp_path) -> None:
    parent = default_system_genome()
    mutation = create_candidate_genome(parent, "candidate", ["rolling_windows"])
    record = build_reproducibility_record(
        candidate_id="candidate_round_trip",
        parent_genome=parent,
        candidate_genome=mutation.genome,
    )
    path = tmp_path / "repro" / "candidate.json"
    db_path = tmp_path / "repro.sqlite3"

    write_reproducibility_record(path, record)
    loaded = read_reproducibility_record(path)
    save_reproducibility_record(str(db_path), loaded)

    assert loaded == record
    table = read_table(db_path, "evo_dev_reproducibility_records")
    assert table.loc[0, "candidate_id"] == "candidate_round_trip"


def test_stable_hash_is_reproducible() -> None:
    left = stable_hash({"b": 2, "a": 1})
    right = stable_hash({"a": 1, "b": 2})

    assert left == right
