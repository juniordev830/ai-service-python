"""Regression tests for safe source package publication."""
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools import package_source as package


@pytest.fixture
def source(tmp_path, monkeypatch):
    root = tmp_path / "source"
    root.mkdir()
    (root / "VERSION").write_text(package.VERSION)
    (root / "a.txt").write_bytes(b"first")
    (root / "b.txt").write_bytes(b"second")
    monkeypatch.setattr(package, "ROOT", root)
    monkeypatch.setattr(package, "FILES", ("VERSION", "a.txt", "b.txt"))
    return root


def test_limit(source, tmp_path):
    (source / "a.txt").write_bytes(b"x" * 2_000_001)
    output = tmp_path / "bundle.zip"
    with pytest.raises(ValueError):
        package.build(output)
    assert not output.exists()


def test_write_failure_never_exposes_archive(source, tmp_path, monkeypatch):
    output = tmp_path / "bundle.zip"

    def fail(*args, **kwargs):
        assert not output.exists()
        raise OSError("simulated write failure")

    monkeypatch.setattr(ZipFile, "writestr", fail)
    with pytest.raises(OSError):
        package.build(output)
    assert list(tmp_path.iterdir()) == [source]


def test_detect_changed_earlier_member(source, tmp_path, monkeypatch):
    original = ZipFile.writestr

    def change(archive, info, content):
        result = original(archive, info, content)
        if info.filename == "b.txt":
            (source / "a.txt").write_bytes(b"changed source")
        return result

    monkeypatch.setattr(ZipFile, "writestr", change)
    output = tmp_path / "bundle.zip"
    with pytest.raises(ValueError):
        package.build(output)
    assert not output.exists()


def test_exact_limit_and_existing_destination(source, tmp_path):
    (source / "a.txt").write_bytes(b"x" * 2_000_000)
    output = tmp_path / "bundle.zip"
    package.build(output)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert len(archive.read("a.txt")) == 2_000_000
    original = output.read_bytes()
    with pytest.raises(FileExistsError):
        package.build(output)
    assert output.read_bytes() == original
