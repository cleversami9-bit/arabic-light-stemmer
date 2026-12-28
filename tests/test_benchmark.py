"""The measurement's own arithmetic, on cases small enough to check by hand."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.benchmark import average_precision, ndcg_at, recall_at, tokenize  # noqa: E402


def test_ndcg_of_a_perfect_ranking_is_one():
    assert ndcg_at(["a", "b"], {"a", "b"}, 10) == 1.0


def test_ndcg_counts_position():
    first = ndcg_at(["a", "x"], {"a"}, 10)
    second = ndcg_at(["x", "a"], {"a"}, 10)
    assert first > second > 0.0


def test_average_precision_matches_the_hand_calculation():
    # hits at ranks 1 and 3 with two relevant documents: (1/1 + 2/3) / 2
    assert abs(average_precision(["a", "x", "b"], {"a", "b"}, 100) - (1 + 2 / 3) / 2) < 1e-9


def test_recall_at_k():
    assert recall_at(["a", "x"], {"a", "b"}, 2) == 0.5
    assert recall_at(["x"], {"a"}, 2) == 0.0


def test_a_query_with_no_relevant_documents_scores_zero_rather_than_dividing_by_zero():
    assert average_precision(["a"], set(), 100) == 0.0
    assert ndcg_at(["a"], set(), 10) == 0.0


def test_the_four_policies_differ_in_the_way_the_page_claims():
    text = "المدارس والطلاب"
    raw = tokenize(text, "raw")
    folded = tokenize(text, "folded")
    stemmed = tokenize(text, "stemmed")
    assert raw == ["المدارس", "والطلاب"]
    assert "المدارس" in folded
    assert "مدارس" in stemmed and "المدارس" not in stemmed
    assert len(stemmed) <= len(raw)


def test_stopwords_are_only_dropped_by_the_last_policy():
    text = "الكتاب في المدرسة"
    assert "في" in tokenize(text, "stemmed")
    assert "في" not in tokenize(text, "stemmed+")
