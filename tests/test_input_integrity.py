"""Synthetic checks for Unicode data and regular local file boundaries."""
import json
import os
import subprocess
import sys

import pytest

from src.main import analyze_text
from src.report import MAX_INPUT_BYTES, load_texts, summarize_texts


@pytest.mark.parametrize("text", ["bad\ud800", "good\udfff"])
def test_reject_incomplete_unicode_without_exposing_text(tmp_path, text):
    with pytest.raises(ValueError, match="Unicode"):
        analyze_text(text)
    with pytest.raises(ValueError, match="Unicode"):
        summarize_texts([text])
    payload = json.dumps([text]).encode()
    source = tmp_path / "sample.json"
    source.write_bytes(payload)
    with pytest.raises(ValueError, match="Unicode"):
        load_texts(source)
    result = subprocess.run([sys.executable, "-m", "src.report", "-", "--format", "csv"],
                            input=payload, capture_output=True, timeout=5)
    assert result.returncode == 2 and result.stdout == b""
    assert b"Unicode" in result.stderr
    assert text[:3].encode() not in result.stderr
    assert source.read_bytes() == payload


def test_regular_file_boundary_and_preservation(tmp_path):
    source = tmp_path / "sample.json"
    for size in (MAX_INPUT_BYTES - 1, MAX_INPUT_BYTES, MAX_INPUT_BYTES + 1):
        payload = b'["good"]' + b" " * (size - len(b'["good"]'))
        source.write_bytes(payload)
        if size <= MAX_INPUT_BYTES:
            assert load_texts(source) == ["good"]
        else:
            with pytest.raises(ValueError, match="exceeds"):
                load_texts(source)
        assert source.read_bytes() == payload


@pytest.mark.skipif(os.name != "posix", reason="POSIX symlink and FIFO")
def test_special_files_and_symlink_are_rejected(tmp_path):
    source = tmp_path / "sample.json"
    source.write_bytes(b'["good"]')
    link = tmp_path / "alias"
    link.symlink_to(source)
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    for path in (link, fifo):
        result = subprocess.run([sys.executable, "-m", "src.report", str(path)],
                                capture_output=True, timeout=2)
        assert result.returncode == 2 and result.stdout == b""
        assert str(path).encode() not in result.stderr
    assert source.read_bytes() == b'["good"]'


def test_valid_unicode_is_preserved():
    text = "ótimo 👩‍💻"
    assert analyze_text(text)["text"] == text
    assert summarize_texts([text])["sentiments"]["positive"] == 1


def test_reject_same_size_edit_during_read(tmp_path, monkeypatch, capsys):
    from src import report
    source = tmp_path / "synthetic.json"
    source.write_bytes(b'["good"]')
    original_reader = report.read_texts

    def edit_after_read(stream):
        texts = original_reader(stream)
        source.write_bytes(b'["nice"]')
        # Force a deterministic detectable timestamp change on coarse filesystems.
        timestamp = source.stat().st_mtime_ns
        os.utime(source, ns=(timestamp, timestamp + 2_000_000_000))
        return texts

    monkeypatch.setattr(report, "read_texts", edit_after_read)
    with pytest.raises(ValueError, match="changed"):
        load_texts(source)
    assert source.read_bytes() == b'["nice"]'
    # The CLI must fail without emitting an aggregate or the path.
    with pytest.raises(SystemExit) as error:
        report.cli_main([str(source)])
    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.out == ""
    assert "input: Input file changed" in captured.err
    assert str(source) not in captured.err
    assert "nice" not in captured.err


@pytest.mark.skipif(os.name != "posix", reason="POSIX open-file rename")
def test_reject_replaced_file_after_read(tmp_path, monkeypatch):
    from src import report
    source = tmp_path / "synthetic.json"
    source.write_bytes(b'["good"]')
    replacement = tmp_path / "replacement.json"
    replacement.write_bytes(b'["nice"]')
    previous = tmp_path / "previous.json"
    original_reader = report.read_texts

    def replace_after_read(stream):
        texts = original_reader(stream)
        source.rename(previous)
        replacement.rename(source)
        return texts

    monkeypatch.setattr(report, "read_texts", replace_after_read)
    with pytest.raises(ValueError, match="changed"):
        load_texts(source)
    assert source.read_bytes() == b'["nice"]'
    assert previous.read_bytes() == b'["good"]'
