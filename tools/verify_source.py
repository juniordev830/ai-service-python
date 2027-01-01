"""Exercise the independent source package and local report entry point."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from package_source import FILES, build


def main():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        a, b = root / "a.zip", root / "b.zip"
        build(a)
        build(b)
        data = a.read_bytes()
        if data != b.read_bytes():
            raise RuntimeError("source archives differ")
        source = root / "source"
        with ZipFile(a) as archive:
            if archive.testzip() or archive.namelist() != sorted(FILES):
                raise RuntimeError("invalid source archive")
            archive.extractall(source)
        subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=source, check=True)
        subprocess.run([sys.executable, "tools/update_architecture.py", "--check"],
                       cwd=source, check=True)
        fixture = source / "examples/textos.json"
        original = fixture.read_bytes()

        def cli(*args, payload=None):
            return subprocess.check_output([sys.executable, "-m", "src.report", *args],
                                           cwd=source, input=payload)

        report = json.loads(cli("-", payload=b'["good","bad"," "]'))
        if report["sentiments"] != {"positive": 1, "negative": 1, "neutral": 0}:
            raise RuntimeError("unexpected summary")
        if cli(str(fixture), "--format", "csv") != cli("-", "--format", "csv", payload=original):
            raise RuntimeError("inconsistent file/pipe reports")
        lengths = json.loads(cli("-", "--length-bands", payload=b'["good","bad example"," "]'))
        if lengths["word_count_bands"] != {"1-10": 2, "11-50": 0, "51+": 0}:
            raise RuntimeError("unexpected length bands")
        repeated = json.loads(cli("-", "--duplicates", payload=b'[" good ","good","GOOD"," "]'))
        if repeated["duplicates"] != {"unique_texts": 2, "duplicate_groups": 1, "repeated_entries": 1}:
            raise RuntimeError("unexpected duplicate summary")
        if fixture.read_bytes() != original:
            raise RuntimeError("input modified")
        print(f"Source ZIP: {len(data)} bytes SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
