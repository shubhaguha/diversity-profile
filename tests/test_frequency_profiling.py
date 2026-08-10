"""Tests for the frequency profiling in src/frequency_profiling.py."""
import pandas as pd
import pytest

import src.frequency_profiling as occ


@pytest.fixture
def toy_df():
    return pd.read_csv("data/toy_example.csv")


def test_powerset_covers_all_non_empty_subsets():
    assert list(occ.powerset([1, 2, 3])) == [
        (1,),
        (2,),
        (3,),
        (1, 2),
        (1, 3),
        (2, 3),
        (1, 2, 3),
    ]


def test_powerset_maxlength_stops_at_max_level():
    assert list(occ.powerset_maxlength([1, 2, 3], 2)) == [
        (1,),
        (2,),
        (3,),
        (1, 2),
        (1, 3),
        (2, 3),
    ]


def test_encode_data_prefixes_values_with_column_name(toy_df):
    df = occ.encode_data(toy_df)

    assert df.shape == toy_df.shape
    for col in toy_df.columns:
        assert (df[col] == col + ":" + toy_df[col].astype(str)).all()


def test_encode_data_leaves_input_unchanged(toy_df):
    before = toy_df.copy()
    occ.encode_data(toy_df)

    pd.testing.assert_frame_equal(toy_df, before)


def test_categories_and_cardinalities(toy_df):
    df = occ.encode_data(toy_df)

    categories = occ.get_categories(df)
    assert [sorted(c) for c in categories] == [
        sorted(col + ":" + toy_df[col].astype(str).unique()) for col in toy_df.columns
    ]
    assert occ.get_cardinalities(df) == [2, 2, 2]


def test_countmin_frequencies_match_exact_counts(toy_df):
    """The sketch is an approximation, but must be exact on data this small."""
    df = occ.encode_data(toy_df)

    cms, cms_keys = occ.calc_frequencies_countmin_rowbased_traversal(df)
    exact, exact_keys = occ.calculate_rowbased_exact(df)

    assert cms_keys == exact_keys
    for pattern, count in exact.items():
        assert cms[pattern] == count


def test_countmin_frequencies_are_correct(toy_df):
    df = occ.encode_data(toy_df)
    cms, _ = occ.calc_frequencies_countmin_rowbased_traversal(df)

    # Four of the six rows have Gender == Female, three have Language == English.
    assert cms[str(("Gender:Female",))] == 4
    assert cms[str((" Language: English",))] == 3
    # ('Female', 'English', 'Above 50') occurs twice.
    assert (
        cms[str(("Gender:Female", " Language: English", " Age: Above 50"))] == 2
    )


def test_max_level_limits_pattern_length(toy_df):
    df = occ.encode_data(toy_df)

    _, keys = occ.calc_frequencies_countmin_rowbased_traversal(df, max_level=2)

    assert sorted(keys) == [1, 2]


def test_attribute_comb_frequencies_group_patterns_by_column(toy_df):
    df = occ.encode_data(toy_df)
    cms, keys = occ.calc_frequencies_countmin_rowbased_traversal(df)

    frequencies = occ.calc_attribute_comb_frequencies(list(df), keys, cms)

    # One entry per non-empty combination of the three columns.
    assert len(frequencies) == 7
    # Every row is counted once per single-column combination.
    assert sum(frequencies[("Gender",)]) == len(toy_df)
    assert sum(frequencies[(" Language",)]) == len(toy_df)
