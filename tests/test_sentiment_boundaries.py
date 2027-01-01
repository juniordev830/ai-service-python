"""Regression tests for the heuristic sentiment analyzer."""

import pytest

from src.main import (
    MAX_BATCH_ITEMS,
    MAX_TEXT_CHARACTERS,
    analyze_text,
    batch_analyze,
)


@pytest.mark.parametrize(
    ("sample", "expected"),
    [
        ("not good", "negative"),
        ("não gostei", "negative"),
        ("not bad", "positive"),
        ("good, not bad", "positive"),
        ("not good. excellent", "neutral"),
        ("bad but great", "neutral"),
        ("ordinary words", "neutral"),
        ("good_news", "neutral"),
        ("Жbad", "neutral"),
        ("bom2", "neutral"),
        ("não。 bom", "positive"),
        ("não мир мир мир bom", "positive"),
        ("don’t like this", "neutral"),
        ("isn’t good", "negative"),
    ],
)
def test_sentiment_and_negation_boundaries(sample, expected):
    assert analyze_text(sample)["sentiment"] == expected


def test_trimmed_text_and_word_count():
    result = analyze_text("  very good  ")
    assert result["text"] == "very good"
    assert result["word_count"] == 2
    assert result["method"] == "lexicon_heuristic"


def test_empty_and_non_string_inputs():
    with pytest.raises(ValueError):
        analyze_text("  ")
    with pytest.raises(TypeError):
        analyze_text(None)


def test_text_length_boundary():
    assert analyze_text("a" * MAX_TEXT_CHARACTERS)["word_count"] == 1
    with pytest.raises(ValueError):
        analyze_text("a" * (MAX_TEXT_CHARACTERS + 1))


def test_batch_skips_blank_entries_without_losing_order():
    results = batch_analyze(["good", " ", "bad"])
    assert [result["sentiment"] for result in results] == ["positive", "negative"]


def test_batch_size_and_item_types():
    assert len(batch_analyze(["ok"] * MAX_BATCH_ITEMS)) == MAX_BATCH_ITEMS
    with pytest.raises(ValueError):
        batch_analyze(["ok"] * (MAX_BATCH_ITEMS + 1))
    with pytest.raises(TypeError):
        batch_analyze(["good", 123])


@pytest.mark.parametrize("separator", ["\n", "\r", "\r\n", "\u0085", "\u2028", "\u2029", ":", "："])
def test_negation_does_not_cross_explicit_line_or_clause_boundary(separator):
    # Separate fields/lines are distinct scope segments in this heuristic.
    sample = f"not{separator}good"
    result = analyze_text(sample)
    assert result["sentiment"] == "positive"
    assert result["text"] == sample
    assert analyze_text(f"não{separator}ruim")["sentiment"] == "negative"


def test_inline_whitespace_keeps_negation_scope():
    assert analyze_text("not\tgood")["sentiment"] == "negative"
    assert analyze_text("not   good")["sentiment"] == "negative"


@pytest.mark.parametrize("contraction", [
    "aren't", "haven't", "hasn't", "hadn't", "couldn't", "wouldn't",
    "shouldn't", "mustn't", "needn't", "mightn't",
])
@pytest.mark.parametrize("apostrophe", ["'", "’"])
def test_common_negative_contractions_share_the_same_scope(contraction, apostrophe):
    contraction = contraction.replace("'", apostrophe)
    assert analyze_text(f"{contraction} good")["sentiment"] == "negative"
    assert analyze_text(f"{contraction} bad")["sentiment"] == "positive"
    assert analyze_text(f"{contraction}. good")["sentiment"] == "positive"
    assert analyze_text(f"{contraction} one two three good")["sentiment"] == "positive"


def test_negative_contraction_in_aggregate_report_preserves_privacy():
    from src.report import summarize_texts

    samples = ["The synthetic tests haven't been good.", "The fictional demo shouldn't be bad."]
    result = summarize_texts(samples)
    assert result["sentiments"] == {"positive": 1, "negative": 1, "neutral": 0}
    assert all(sample not in str(result) for sample in samples)


@pytest.mark.parametrize('separator', ['\v', '\f', '\x1c', '\x1d', '\x1e', '．'])
def test_additional_line_and_fullwidth_period_boundaries(separator):
    assert analyze_text(f'not{separator}good')['sentiment'] == 'positive'
    assert analyze_text(f'não{separator}ruim')['sentiment'] == 'negative'
