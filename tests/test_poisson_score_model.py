import numpy as np

from src.models.poisson_score_model import predict_scoreline, scoreline_probability_matrix


def test_poisson_scoreline_probabilities_sum_to_one() -> None:
    prediction = predict_scoreline(1.4, 1.1, max_goals=6)

    total = (
        prediction.home_win_probability
        + prediction.draw_probability
        + prediction.away_win_probability
    )
    assert prediction.matrix.shape == (7, 7)
    assert np.isclose(prediction.matrix.sum(), 1.0)
    assert np.isclose(total, 1.0)
    assert isinstance(prediction.most_likely_score, tuple)


def test_scoreline_matrix_handles_zero_expectations() -> None:
    matrix = scoreline_probability_matrix(0.0, 0.0)

    assert matrix.shape == (7, 7)
    assert np.isclose(matrix.sum(), 1.0)
    assert matrix[0, 0] == matrix.max()
