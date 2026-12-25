"""Create a deterministic local source bundle for private validation."""
import argparse
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0"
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
    "tests/test_sentiment_regression.py", "tools/update_architecture.py",
    "tools/benchmark.py", "tools/package_source.py", "tools/verify_source.py",
)


def build(output: Path) -> None:
    if (ROOT / "VERSION").read_text().strip() != VERSION:
        raise ValueError("unexpected package version")
    assets = []
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"expected regular source file: {name}")
        assets.append((name, path.read_bytes()))
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, content in assets:
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "dist" / f"ai-service-python-{VERSION}-source.zip")
    build(parser.parse_args().output)
