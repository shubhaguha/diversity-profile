"""Tests for the coverage calculation in src/coverage.py.

The toy dataset has three binary attributes, so the full pattern space is small
enough to state the expected uncovered patterns explicitly:

    Gender    Language   Age
    Female    English    Under 25
    Nonbinary Mandarin   Above 50
    Female    Mandarin   Under 25
    Female    English    Above 50
    Female    English    Above 50
    Nonbinary Mandarin   Above 50
"""
import pandas as pd
import pytest

import src.coverage as cov
import src.frequency_profiling as occ

GENDER, LANGUAGE, AGE = "Gender", " Language", " Age"
FEMALE, NONBINARY = f"{GENDER}:Female", f"{GENDER}:Nonbinary"
ENGLISH, MANDARIN = f"{LANGUAGE}: English", f"{LANGUAGE}: Mandarin"
UNDER25, ABOVE50 = f"{AGE}: Under 25", f"{AGE}: Above 50"


@pytest.fixture
def profile():
    """Frequency counts, keys and categories for the toy dataset.

    Uses the CountMinSketch the app uses: the search-based functions look up
    patterns that are absent from the dataset and rely on getting back 0
    rather than a KeyError.
    """
    df = occ.encode_data(pd.read_csv("data/toy_example.csv"))
    freq_count, keys = occ.calc_frequencies_countmin_rowbased_traversal(df)
    return freq_count, keys, occ.get_categories(df)


def test_combinatorial_sum_counts_the_full_pattern_space():
    # Every attribute contributes its cardinality plus the null value:
    # (1 + 1) * (2 + 1) * (3 + 1).
    assert cov.combinatorial_sum([1, 2, 3]) == 24


def test_combinatorial_sum_of_three_binary_attributes():
    # Three binary attributes: 3 * 3 * 3 patterns, including the null value.
    assert cov.combinatorial_sum([2, 2, 2]) == 27


def test_gen_parents_drops_one_element_at_a_time():
    assert cov.gen_parents(("a", "b", "c")) == [("a", "b"), ("a", "c"), ("b", "c")]


def test_gen_parents_of_single_element_pattern_is_empty():
    assert cov.gen_parents(("a",)) == []


def test_get_level_mups_filters_by_pattern_length():
    mups = [("a",), ("a", "b"), ("b", "c"), ("a", "b", "c")]

    assert cov.get_level_mups(mups, 2) == [("a", "b"), ("b", "c")]


def test_baseline_coverage_finds_all_uncovered_patterns(profile):
    freq_count, keys, categories = profile

    unseen = cov.baseline_coverage_with_keys_all_combs(keys, categories, freq_count)

    assert unseen[2] == {(NONBINARY, ENGLISH), (NONBINARY, UNDER25)}
    assert unseen[3] == {
        (FEMALE, MANDARIN, ABOVE50),
        (NONBINARY, ENGLISH, UNDER25),
        (NONBINARY, ENGLISH, ABOVE50),
        (NONBINARY, MANDARIN, UNDER25),
    }


def test_freqwalk_finds_the_maximal_uncovered_patterns(profile):
    """A MUP is uncovered and has no uncovered parent."""
    freq_count, _, categories = profile

    mups = cov.freqwalk_frequency_weight(categories, freq_count)

    assert mups.get(1, set()) == set()
    assert mups[2] == {(NONBINARY, ENGLISH), (NONBINARY, UNDER25)}
    # The other three uncovered level-3 patterns all descend from a level-2 MUP.
    assert mups[3] == {(FEMALE, MANDARIN, ABOVE50)}


def test_freqwalk_mups_are_a_subset_of_all_uncovered_patterns(profile):
    freq_count, keys, categories = profile

    unseen = cov.baseline_coverage_with_keys_all_combs(keys, categories, freq_count)
    mups = cov.freqwalk_frequency_weight(categories, freq_count)

    for level, patterns in mups.items():
        assert patterns <= unseen[level]


def test_freqwalk_agrees_with_searchbased_baseline(profile):
    freq_count, keys, categories = profile

    mups = cov.freqwalk_frequency_weight(categories, freq_count)
    baseline = cov.baseline_coverage_with_keys_searchbased(
        keys, categories, freq_count
    )

    assert {k: v for k, v in mups.items() if v} == {
        k: v for k, v in baseline.items() if v
    }


def test_higher_threshold_uncovers_more_patterns(profile):
    """A pattern seen fewer than `threshold` times counts as uncovered."""
    freq_count, _, categories = profile

    at_1 = cov.freqwalk_frequency_weight(categories, freq_count, threshold=1)
    at_3 = cov.freqwalk_frequency_weight(categories, freq_count, threshold=3)

    assert sum(len(v) for v in at_3.values()) > sum(len(v) for v in at_1.values())
    # 'Female' (4 rows) clears a threshold of 3, ' Nonbinary' (2 rows) does not.
    assert (NONBINARY,) in at_3[1]
    assert (FEMALE,) not in at_3.get(1, set())


def test_rare_attributes_are_reported_below_the_threshold(profile):
    freq_count, _, categories = profile

    rare = cov.get_rare_attributes(categories, freq_count, no_rows=6, threshold=0.5)

    # ' Nonbinary' appears in 2 of 6 rows, i.e. below 50%.
    assert rare[NONBINARY] == [2, pytest.approx(100 / 3)]
    assert FEMALE not in rare
