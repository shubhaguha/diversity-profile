"""Tests for the frequency profiling in src/frequency_profiling.py."""
import math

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


def test_frequencies_are_correct(toy_df):
    df = occ.encode_data(toy_df)
    counts, _ = occ.calculate_rowbased_exact(df)

    # Four of the six rows have Gender == Female, three have Language == English.
    assert counts[str(("Gender:Female",))] == 4
    assert counts[str((" Language: English",))] == 3
    # ('Female', 'English', 'Above 50') occurs twice.
    assert (
        counts[str(("Gender:Female", " Language: English", " Age: Above 50"))] == 2
    )


def test_unseen_pattern_counts_as_zero(toy_df):
    """The coverage search looks up patterns that are not in the dataset."""
    df = occ.encode_data(toy_df)
    counts, _ = occ.calculate_rowbased_exact(df)

    absent = str(("Gender:Nonbinary", " Language: English"))
    assert counts[absent] == 0
    # Reading an absent pattern must not grow the table.
    assert absent not in counts


def test_every_row_is_counted_once_per_column_combination(toy_df):
    """At level L each row contributes one pattern per L-column combination."""
    df = occ.encode_data(toy_df)
    counts, keys = occ.calculate_rowbased_exact(df)

    for level, patterns in keys.items():
        expected = len(toy_df) * math.comb(len(toy_df.columns), level)
        assert sum(counts[str(p)] for p in patterns) == expected, level


def test_exact_counts_agree_with_the_countminsketch(toy_df):
    """The app used to count with a CountMinSketch. Where bounter is still
    installed for the benchmarks in experiments/, check the swap changed no
    counts: the sketch only ever overestimates, and not on data this small."""
    pytest.importorskip("bounter", reason="bounter is a --dev dependency")
    df = occ.encode_data(toy_df)

    exact, exact_keys = occ.calculate_rowbased_exact(df)
    cms, cms_keys = occ.calc_frequencies_countmin_rowbased_traversal(df)

    assert exact_keys == cms_keys
    for pattern, count in exact.items():
        assert cms[pattern] == count


def test_max_level_limits_pattern_length(toy_df):
    df = occ.encode_data(toy_df)

    _, keys = occ.calculate_rowbased_exact(df, max_level=2)

    assert sorted(keys) == [1, 2]


def test_attribute_comb_frequencies_group_patterns_by_column(toy_df):
    df = occ.encode_data(toy_df)
    counts, keys = occ.calculate_rowbased_exact(df)

    frequencies = occ.calc_attribute_comb_frequencies(list(df), keys, counts)

    # One entry per non-empty combination of the three columns.
    assert len(frequencies) == 7
    # Every row is counted once per single-column combination.
    assert sum(frequencies[("Gender",)]) == len(toy_df)
    assert sum(frequencies[(" Language",)]) == len(toy_df)
