"""Tests for the JSON aggregation CLI: no external services or NLP models."""

import json
import subprocess
import sys

import pytest

from src.report import MAX_INPUT_BYTES, cli_main, compare_texts, load_texts, summarize_texts


def test_mixed_sentiments_and_empty_items_are_counted():
    original = ["Adorei, ótimo trabalho!", "I hate this", "registro normal", "  ", ""]
    report = summarize_texts(original)
    assert report["submitted"] == 5
    assert report["analyzed"] == 3
    assert report["ignored_empty"] == 2
    assert report["sentiments"] == {"positive": 1, "negative": 1, "neutral": 1}
    assert report["total_words"] == 8
    assert report["longest_text_words"] == 3
    assert report["median_text_words"] == 3
    assert report["method"] == "lexicon_heuristic"
    assert original[0] == "Adorei, ótimo trabalho!"


def test_empty_batch_generates_explicit_zeros():
    report = summarize_texts([])
    assert report["analyzed"] == 0
    assert report["sentiments"] == {"positive": 0, "negative": 0, "neutral": 0}
    assert report["total_words"] == 0
    assert report["longest_text_words"] == 0
    assert report["median_text_words"] is None


def test_median_excludes_blank_text_and_averages_the_middle_pair():
    report = summarize_texts(["um", "", "um dois três quatro"])
    assert report["median_text_words"] == 2.5


def test_does_not_leak_original_text_into_report():
    sensitive_example = "Minha anotação pessoal fictícia: odeio atrasos!"
    output = json.dumps(summarize_texts([sensitive_example]), ensure_ascii=False)
    assert sensitive_example not in output
    assert "anotação pessoal" not in output
    assert "lexicon_heuristic" in output


def test_batch_limits_and_invalid_items():
    with pytest.raises(TypeError):
        summarize_texts("not a list")
    with pytest.raises(TypeError):
        summarize_texts(["texto válido", 42])
    with pytest.raises(ValueError, match="100"):
        summarize_texts(["ótimo"] * 101)
    with pytest.raises(ValueError, match="10000"):
        summarize_texts(["x" * 10_001])


def test_load_valid_local_json(tmp_path):
    file = tmp_path / "sample.json"
    file.write_text(json.dumps(["ótimo", "ruim"], ensure_ascii=False), encoding="utf-8")
    assert load_texts(file) == ["ótimo", "ruim"]


@pytest.mark.parametrize("payload", ['{"text":"ótimo"}', '[true]', '[] not json', '\xff'])
def test_rejects_wrong_json_shapes_or_encoding(tmp_path, payload):
    file = tmp_path / "bad.json"
    file.write_bytes(payload.encode("latin1"))
    with pytest.raises(ValueError):
        load_texts(file)


def test_utf8_bom_is_accepted_without_altering_accented_text(tmp_path):
    file = tmp_path / "bom.json"
    file.write_bytes(bytes([0xEF, 0xBB, 0xBF]) + '["ótimo", "não gostei"]'.encode("utf-8"))
    assert load_texts(file) == ["ótimo", "não gostei"]


def test_utf16_bom_is_not_accepted_as_utf8(tmp_path):
    file = tmp_path / "utf16.json"
    file.write_bytes('["bom"]'.encode("utf-16"))
    with pytest.raises(ValueError, match="UTF-8 JSON"):
        load_texts(file)


def test_rejects_oversized_local_file(tmp_path):
    file = tmp_path / "large.json"
    file.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
    with pytest.raises(ValueError, match="exceeds"):
        load_texts(file)


def test_cli_writes_json_summary_without_repeating_text(tmp_path, capsys):
    file = tmp_path / "samples.json"
    file.write_text(json.dumps(["boa notícia", "ruim", " "]), encoding="utf-8")
    result = cli_main([str(file)])
    assert result == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    parsed = json.loads(captured.out)
    assert parsed["sentiments"]["positive"] == 1
    assert parsed["sentiments"]["negative"] == 1
    assert parsed["ignored_empty"] == 1
    assert "boa notícia" not in captured.out


def test_cli_errors_exit_with_nonzero_code(tmp_path, capsys):
    missing = tmp_path / "nonexistent.json"
    with pytest.raises(SystemExit) as exc:
        cli_main([str(missing)])
    assert exc.value.code == 2
    assert "Error:" in capsys.readouterr().err


def test_sentiment_percentages_use_analyzed_samples_only():
    report = summarize_texts(["good", "bad", "ordinary", " ", ""])
    assert report["analyzed"] == 3
    assert report["sentiment_percentages"] == {
        "positive": 33.33,
        "negative": 33.33,
        "neutral": 33.33,
    }


def test_empty_report_percentages_are_zero():
    report = summarize_texts([" ", ""])
    assert report["analyzed"] == 0
    assert report["sentiment_percentages"] == {
        "positive": 0.0,
        "negative": 0.0,
        "neutral": 0.0,
    }


def run_cli(*args, payload):
    return subprocess.run(
        [sys.executable, "-m", "src.report", *args],
        input=payload, capture_output=True, timeout=10,
    )


def test_stdin_matches_file_with_bom_and_does_not_repeat_the_source(tmp_path):
    payload = '["ótimo trabalho", "ruim", " "]'.encode("utf-8-sig")
    samples = tmp_path / "samples.json"
    samples.write_bytes(payload)
    for format_name in ("json", "csv"):
        from_stdin = run_cli("-", "--format", format_name, payload=payload)
        from_file = run_cli(str(samples), "--format", format_name, payload=b"")
        assert from_stdin.returncode == from_file.returncode == 0
        assert from_stdin.stdout == from_file.stdout
        assert "ótimo trabalho".encode() not in from_stdin.stdout


def test_stdin_as_baseline_and_rejects_double_pipe(tmp_path):
    samples = tmp_path / "current.json"
    samples.write_text('["good"]', encoding="utf-8")
    compared = run_cli(str(samples), "--baseline", "-", payload=b'["bad"]')
    assert compared.returncode == 0
    assert json.loads(compared.stdout)["changes"]["negative"]["count_delta"] == -1
    both = run_cli("-", "--baseline", "-", payload=b"[]")
    assert both.returncode == 2
    assert not both.stdout
    assert b"not both" in both.stderr


@pytest.mark.parametrize(("payload", "message"), [
    (b" " * (MAX_INPUT_BYTES + 1), b"Input exceeds"),
    (b"{bad JSON}", b"valid UTF-8 JSON"),
], ids=["oversize", "malformed"])
def test_stdin_reuses_size_and_format_validation(payload, message):
    result = run_cli("-", payload=payload)
    assert result.returncode == 2
    assert not result.stdout
    assert message in result.stderr


@pytest.mark.parametrize(("payload", "message"), [
    (b'{"note":"MARCADOR_FICTICIO"}', b"root must be a list"),
    (json.dumps(["x" * 10_001]).encode(), b"10000"),
])
def test_compare_identifies_invalid_stdin_baseline_without_exposing_source(
    tmp_path, payload, message
):
    current = tmp_path / "current.json"
    current.write_text('["good"]', encoding="utf-8")
    result = run_cli(str(current), "--baseline", "-", payload=payload)
    assert result.returncode == 2
    assert result.stdout == b""
    assert b"Error: baseline:" in result.stderr
    assert message in result.stderr
    assert b"MARCADOR_FICTICIO" not in result.stderr


def test_compare_reports_invalid_input_before_opening_baseline(tmp_path):
    missing = tmp_path / "DO_NOT_SHOW_PATH.json"
    result = run_cli("-", "--baseline", str(missing), payload=b"[42]")
    assert result.returncode == 2
    assert result.stdout == b""
    assert b"Error: input:" in result.stderr
    assert b"must be a string" in result.stderr
    assert b"DO_NOT_SHOW_PATH" not in result.stderr


def test_compare_identifies_missing_baseline_without_exposing_path(tmp_path):
    missing = tmp_path / "DO_NOT_SHOW_PATH.json"
    result = run_cli("-", "--baseline", str(missing), payload=b'["good"]')
    assert result.returncode == 2
    assert result.stdout == b""
    assert b"Error: baseline:" in result.stderr
    assert b"DO_NOT_SHOW_PATH" not in result.stderr


def test_cli_aggregate_respects_line_boundary_and_preserves_source(tmp_path):
    source = tmp_path / "lines.json"
    original = json.dumps(["not\ngood", "não\r\nbom", "not good"]).encode()
    source.write_bytes(original)
    result = subprocess.run(
        [sys.executable, "-m", "src.report", str(source)],
        capture_output=True, check=True, timeout=5,
    )
    report = json.loads(result.stdout)
    assert report["sentiments"] == {"positive": 2, "negative": 1, "neutral": 0}
    assert b"not\\ngood" not in result.stdout
    assert "text" not in report
    assert source.read_bytes() == original


def test_cli_aggregate_respects_additional_line_boundaries_and_fullwidth_period():
    samples = ['not\vgood', 'not\fgood', 'not\x1cgood', 'not\x1dgood',
               'not\x1egood', 'not．good', 'not good']
    result = run_cli('-', payload=json.dumps(samples).encode('utf-8'))
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report['sentiments'] == {
        'positive': 6, 'negative': 1, 'neutral': 0,
    }
    assert 'text' not in report
    assert all(json.dumps(sample, ensure_ascii=False).encode('utf-8')
               not in result.stdout for sample in samples)


def test_evidence_distinguishes_no_matches_balanced_and_directional():
    report = summarize_texts(["texto fictício", "good but bad", "not bad", " ", "bad"], include_evidence=True)
    assert report["lexicon_evidence"] == {
        "unmatched": 1, "balanced": 1, "directional": 2,
    }
    assert report["sentiments"] == {"positive": 1, "negative": 1, "neutral": 2}
    assert "lexicon_evidence" not in summarize_texts(["good"])
    assert summarize_texts([], include_evidence=True)["lexicon_evidence"] == {
        "unmatched": 0, "balanced": 0, "directional": 0,
    }


def test_cli_evidence_comparison_private_and_json_only(tmp_path):
    baseline = tmp_path / "baseline.json"
    baseline.write_text('["confidential fictitious", "good"]', encoding="utf-8")
    before = baseline.read_bytes()
    args = [sys.executable, "-m", "src.report", "-", "--baseline", str(baseline), "--evidence"]
    result = subprocess.run(args, input='["not good but great", "private synthetic"]',
                            text=True, capture_output=True, timeout=10, check=True)
    report = json.loads(result.stdout)
    assert report["current"]["lexicon_evidence"] == {"unmatched": 1, "balanced": 1, "directional": 0}
    assert report["baseline"]["lexicon_evidence"] == {"unmatched": 1, "balanced": 0, "directional": 1}
    assert "private synthetic" not in result.stdout
    assert "confidential fictitious" not in result.stdout
    assert baseline.read_bytes() == before
    result = subprocess.run(args + ["--format", "csv"], input='[]', text=True,
                            capture_output=True, timeout=10)
    assert result.returncode == 2
    assert result.stdout == ""


def test_length_bands_boundaries_and_empty_inputs():
    samples = ["fictício " * n for n in (1, 10, 11, 50, 51)] + [" "]
    report = summarize_texts(samples, include_length_bands=True)
    assert report["word_count_bands"] == {"1-10": 2, "11-50": 2, "51+": 1}
    assert sum(report["word_count_bands"].values()) == report["analyzed"]
    assert "word_count_bands" not in summarize_texts(samples)
    compared = compare_texts(samples, [], include_length_bands=True)
    assert compared["current"]["word_count_bands"] == report["word_count_bands"]
    assert compared["baseline"]["word_count_bands"] == {"1-10": 0, "11-50": 0, "51+": 0}
    assert summarize_texts([], include_length_bands=True)["word_count_bands"] == {
        "1-10": 0, "11-50": 0, "51+": 0,
    }


def test_cli_length_bands_comparison_and_validation(tmp_path):
    baseline = tmp_path / "baseline.json"
    original = b'["fictional sample"]'
    baseline.write_bytes(original)
    payload = json.dumps(["private synthetic marker", "sample " * 51, ""]).encode()
    args = ["-", "--baseline", str(baseline), "--length-bands", "--evidence"]
    result = run_cli(*args, payload=payload)
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["current"]["word_count_bands"] == {"1-10": 1, "11-50": 0, "51+": 1}
    assert report["baseline"]["word_count_bands"] == {"1-10": 1, "11-50": 0, "51+": 0}
    assert b"private synthetic" not in result.stdout
    assert baseline.read_bytes() == original
    for extra, invalid in [(["--format", "csv"], payload), ([], b'["sample", 42]')]:
        failed = run_cli(*args, *extra, payload=invalid)
        assert failed.returncode == 2
        assert not failed.stdout


def test_duplicate_summary_exact_trimmed_and_case_sensitive():
    samples = [" good ", "good", "GOOD", "a\u0301", "á", "good", " ", "x", "x"]
    expected = {"unique_texts": 5, "duplicate_groups": 2, "repeated_entries": 3}
    report = summarize_texts(samples, include_duplicates=True)
    assert report["duplicates"] == expected
    assert report["analyzed"] == expected["unique_texts"] + expected["repeated_entries"]
    assert report["sentiments"] == summarize_texts(samples)["sentiments"]
    assert "duplicates" not in summarize_texts(samples)
    assert summarize_texts([], include_duplicates=True)["duplicates"] == {
        "unique_texts": 0, "duplicate_groups": 0, "repeated_entries": 0,
    }
    compared = compare_texts(samples, ["x", "x"], include_duplicates=True)
    assert compared["current"]["duplicates"] == expected
    assert compared["baseline"]["duplicates"]["repeated_entries"] == 1


def test_cli_duplicate_summary_private_json_only(tmp_path):
    baseline = tmp_path / "baseline.json"
    original = b'["private fake marker", "private fake marker"]'
    baseline.write_bytes(original)
    args = ["-", "--baseline", str(baseline), "--duplicates", "--evidence"]
    payload = b'[" example ", "example", "", "other example"]'
    result = run_cli(*args, payload=payload)
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert report["current"]["duplicates"] == {
        "unique_texts": 2, "duplicate_groups": 1, "repeated_entries": 1,
    }
    assert report["baseline"]["duplicates"]["repeated_entries"] == 1
    assert b"private fake marker" not in result.stdout
    assert b"other example" not in result.stdout
    assert baseline.read_bytes() == original
    assert run_cli(*args, "--format", "csv", payload=payload).returncode == 2
    invalid = run_cli(*args, payload=b'["example", 12]')
    assert invalid.returncode == 2 and not invalid.stdout
