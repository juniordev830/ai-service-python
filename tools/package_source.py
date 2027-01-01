"""Create a deterministic local source bundle for private validation."""
import argparse
import os
import stat
from tempfile import NamedTemporaryFile
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0"
MAX_SOURCE_BYTES = 2_000_000
FILES = (
    ".github/workflows/architecture-map.yml", ".github/workflows/ci.yml",
    ".github/workflows/portfolio-checks.yml", ".gitignore", "CHANGELOG.md",
    "README.md", "VERSION", "VSCODE_SETUP.md", "requirements.txt",
    "docs/ENGENHARIA_REVERSA.md", "docs/GUIA_DE_VALIDACAO.md",
    "docs/specs/diagnostico-lote.md", "docs/specs/taxas-comparativas-indefinidas.md",
    "examples/textos.json", "src/main.py", "src/report.py",
    "tests/test_architecture_map.py", "tests/test_comparison.py",
    "tests/test_csv_report.py", "tests/test_deep_json_report.py",
    "tests/test_double_negation.py", "tests/test_input_integrity.py",
    "tests/test_main.py", "tests/test_report.py", "tests/test_sentiment_boundaries.py",
    "tests/test_sentiment_regression.py", "tests/test_source_package.py",
    "tools/update_architecture.py",
    "tools/benchmark.py", "tools/package_source.py", "tools/verify_source.py",
)


def snapshot(path: Path) -> tuple[int, ...]:
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or path.resolve() != path:
        raise ValueError("expected regular source file")
    return identity(metadata)


def identity(metadata: os.stat_result) -> tuple[int, ...]:
    return (metadata.st_dev, metadata.st_ino, metadata.st_mode,
            metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns)


def read_source(path: Path, expected: tuple[int, ...]) -> bytes:
    flags = (os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if identity(os.fstat(stream.fileno())) != expected:
            raise ValueError("source changed during read")
        if expected[3] > MAX_SOURCE_BYTES:
            raise ValueError("source exceeds byte limit")
        content = stream.read(MAX_SOURCE_BYTES + 1)
        if len(content) > MAX_SOURCE_BYTES:
            raise ValueError("source exceeds byte limit")
        if identity(os.fstat(stream.fileno())) != expected or snapshot(path) != expected:
            raise ValueError("source changed during read")
    return content


def build(output: Path) -> None:
    sources = {name: snapshot(ROOT / name) for name in sorted(FILES)}
    assets = {name: read_source(ROOT / name, expected)
              for name, expected in sources.items()}
    if assets["VERSION"].decode("utf-8").strip() != VERSION:
        raise ValueError("unexpected package version")

    def check_sources() -> None:
        for name, expected in sources.items():
            if snapshot(ROOT / name) != expected:
                raise ValueError("source changed during packaging")

    check_sources()
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = None
    try:
        with NamedTemporaryFile(dir=output.parent, prefix=".source-",
                                suffix=".tmp", delete=False) as stream:
            staging = Path(stream.name)
            with ZipFile(stream, "w", compression=ZIP_STORED) as archive:
                for name, content in assets.items():
                    info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, content)
            stream.flush()
            os.fsync(stream.fileno())
        with ZipFile(staging) as archive:
            if archive.namelist() != sorted(FILES) or archive.testzip() is not None:
                raise ValueError("invalid staged archive")
        check_sources()
        os.link(staging, output)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "dist" / f"ai-service-python-{VERSION}-source.zip")
    build(parser.parse_args().output)
