from src.evo_dev.system_genome import SystemGenome, default_system_genome


def test_system_genome_can_be_saved_loaded_and_reproduced(tmp_path) -> None:
    genome = default_system_genome()
    path = tmp_path / "genomes" / "system_genome.json"

    genome.save(path)
    loaded = SystemGenome.load(path)

    assert loaded == genome
    assert loaded.reproducibility_hash() == genome.reproducibility_hash()
    assert loaded.role == "system_improvement_only"
    assert loaded.context_expression_rules["llm_may_change_probabilities"] is False


def test_system_genome_is_recipe_not_prediction() -> None:
    genome = default_system_genome()
    payload = genome.to_dict()

    assert "team_elo_settings" in payload
    assert "model_hyperparameters" in payload
    assert "home_win_probability" not in payload
    assert "away_win_probability" not in payload


def test_system_genome_allows_explicit_non_protected_mutation() -> None:
    genome = default_system_genome()
    mutated = genome.with_mutation("model_family", "sklearn_logistic_regression")

    assert mutated.model_family == "sklearn_logistic_regression"
    assert mutated.reproducibility_hash() != genome.reproducibility_hash()


def test_system_genome_rejects_unknown_fields_on_load() -> None:
    payload = default_system_genome().to_dict()
    payload["unexpected"] = True

    try:
        SystemGenome.from_dict(payload)
    except ValueError as exc:
        assert "Unknown genome fields" in str(exc)
    else:
        raise AssertionError("Unknown genome fields should be rejected")

