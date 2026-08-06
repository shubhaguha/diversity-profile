"""Tests for the heterogeneity measures in src/entropy.py."""
import numpy as np
import pytest

import src.entropy as entropy


def test_hill_number_of_order_zero_is_the_species_count():
    assert entropy.calc_hill_numbers([5, 3, 2], [0]) == [pytest.approx(3)]


def test_hill_numbers_ignore_zero_counts():
    assert entropy.calc_hill_numbers([5, 3, 2, 0], [0]) == [pytest.approx(3)]


def test_hill_numbers_of_a_uniform_distribution_equal_the_species_count():
    """A perfectly even distribution has the same diversity at every order q."""
    hill = entropy.calc_hill_numbers([4, 4, 4, 4], [0, 1, 2, 3])

    assert hill == pytest.approx([4, 4, 4, 4])


def test_hill_numbers_decrease_as_q_increases_for_uneven_data():
    """Higher orders weight abundant species more, so diversity drops."""
    hill = entropy.calc_hill_numbers([100, 10, 1], [0, 1, 2, 3])

    assert all(a > b for a, b in zip(hill, hill[1:]))


def test_hill_number_of_order_one_is_the_exponential_of_shannon_entropy():
    data = [7, 2, 1]
    proportions = np.array(data) / sum(data)
    shannon = -sum(proportions * np.log(proportions))

    assert entropy.calc_hill_numbers(data, [1]) == [pytest.approx(np.exp(shannon))]


def test_true_shannon_entropy_is_zero_for_a_single_category():
    assert entropy.get_true_shannon_entropy([1.0]) == pytest.approx(0)


def test_true_shannon_entropy_is_maximal_for_a_uniform_distribution():
    uniform = entropy.get_true_shannon_entropy([0.25, 0.25, 0.25, 0.25])
    skewed = entropy.get_true_shannon_entropy([0.7, 0.1, 0.1, 0.1])

    assert uniform > skewed


def test_js_distance_is_zero_for_a_uniform_distribution():
    """The distance is measured against the uniform distribution."""
    assert entropy.get_js_distance([3, 3, 3]) == pytest.approx(0)


def test_js_distance_grows_as_the_distribution_gets_more_skewed():
    close = entropy.get_js_distance([4, 6])
    far = entropy.get_js_distance([1, 9])

    assert 0 < close < far


def test_js_distance_is_largest_for_a_fully_concentrated_distribution():
    """It never reaches the bound of 1: the uniform reference always overlaps."""
    concentrated = entropy.get_js_distance([0, 10])

    assert entropy.get_js_distance([1, 9]) < concentrated < 1


def test_js_distance_of_empty_input_is_zero():
    assert entropy.get_js_distance([]) == 0
