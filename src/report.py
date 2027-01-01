"""Privacy-minded aggregate reports over the existing lexicon text analyzer.

No external APIs, model inference or persistence is performed. The sentiment
labels are heuristic demonstrations, not validated predictions.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
import io
import json
import os
import stat
from pathlib import Path
from statistics import median
import sys
from typing import Any, BinaryIO, Sequence

from .main import batch_analyze, validate_unicode

MAX_INPUT_BYTES = 2_000_000
SENTIMENT_LABELS = ("positive", "negative", "neutral")


def summarize_texts(texts: list[str], *, include_evidence: bool = False,
                    include_length_bands: bool = False,
                    include_duplicates: bool = False) -> dict[str, Any]:
    """Return aggregate statistics without including any of the original text.

    Empty/whitespace-only strings are ignored by the existing analyzer.
    Validation and batch size limits are delegated to batch_analyze.
    """
    if not isinstance(texts, list):
        raise TypeError("texts must be a list")
    results = batch_analyze(texts, include_evidence=include_evidence)
    evidence = dict.fromkeys(("unmatched", "balanced", "directional"), 0)
    counts = {label: 0 for label in SENTIMENT_LABELS}
    word_counts = []
    for result in results:
        sentiment = result["sentiment"]
        if sentiment not in counts:
            raise ValueError("Unexpected sentiment label in analysis result")
        counts[sentiment] += 1
        if include_evidence:
            evidence[result["lexicon_evidence"]] += 1
        word_counts.append(result["word_count"])

    # Use analyzed texts as the denominator; skipped empty entries are excluded.
    percentages = {
        label: round(100 * count / len(results), 2) if results else 0.0
        for label, count in counts.items()
    }

    report = {
        "method": "lexicon_heuristic",
        "submitted": len(texts),
        "analyzed": len(results),
        "ignored_empty": len(texts) - len(results),
        "sentiments": counts,
        "sentiment_percentages": percentages,
        "total_words": sum(word_counts),
        "longest_text_words": max(word_counts, default=0),
        "median_text_words": median(word_counts) if word_counts else None,
        "notice": "Heuristic demonstration; not a calibrated AI prediction.",
    }
    if include_evidence:
        report["lexicon_evidence"] = evidence
    if include_length_bands:
        bands = dict.fromkeys(("1-10", "11-50", "51+"), 0)
        for count in word_counts:
            bands["1-10" if count <= 10 else "11-50" if count <= 50 else "51+"] += 1
        report["word_count_bands"] = bands
    if include_duplicates:
        frequencies = Counter(result["text"] for result in results)
        report["duplicates"] = {
            "unique_texts": len(frequencies),
            "duplicate_groups": sum(count > 1 for count in frequencies.values()),
            "repeated_entries": len(results) - len(frequencies),
        }
    return report


def _file_snapshot(metadata: os.stat_result) -> tuple[int, ...]:
    """Identify a file and detect ordinary changes without exposing its path."""
    return (metadata.st_dev, metadata.st_ino, metadata.st_size,
            metadata.st_mtime_ns, metadata.st_ctime_ns)


def load_texts(path: Path) -> list[str]:
    """Read a local UTF-8 JSON list, size-capped before parsing."""
    initial = path.lstat()
    if not stat.S_ISREG(initial.st_mode):
        raise ValueError("Input path must reference an existing regular file")
    # Do not block if a regular file is replaced by a FIFO after preflight.
    # On POSIX reject final-component symlink replacement when opening.
    flags = (os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("Input path must reference an existing regular file")
        snapshot = _file_snapshot(metadata)
        if _file_snapshot(initial) != snapshot:
            raise ValueError("Input file changed during read")
        if metadata.st_size > MAX_INPUT_BYTES:
            raise ValueError(f"Input exceeds {MAX_INPUT_BYTES} bytes")
        texts = read_texts(stream)
        if _file_snapshot(os.fstat(stream.fileno())) != snapshot:
            raise ValueError("Input file changed during read")
        try:
            current = path.lstat()
        except FileNotFoundError:
            raise ValueError("Input file changed during read") from None
        if not stat.S_ISREG(current.st_mode) or _file_snapshot(current) != snapshot:
            raise ValueError("Input file changed during read")
        return texts


def read_texts(stream: BinaryIO) -> list[str]:
    """Apply the same size and UTF-8 JSON checks to files and stdin."""
    raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"Input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        data: Any = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Input must be valid UTF-8 JSON") from exc

    if not isinstance(data, list):
        raise ValueError("Input JSON root must be a list of strings")
    if any(not isinstance(text, str) for text in data):
        raise ValueError("Every item in input JSON must be a string")
    for text in data:
        validate_unicode(text)
    return data


def compare_texts(current: list[str], baseline: list[str], *, include_evidence: bool = False,
                  include_length_bands: bool = False,
                  include_duplicates: bool = False) -> dict[str, Any]:
    """Compare label shares between batches without exposing source text.

    Shares use analyzed samples, excluding empty entries. An empty side has
    no defined percentage; do not imply a zero rate or a measured change.
    """
    return _compare_summaries(
        summarize_texts(current, include_evidence=include_evidence,
                        include_length_bands=include_length_bands,
                        include_duplicates=include_duplicates),
        summarize_texts(baseline, include_evidence=include_evidence,
                        include_length_bands=include_length_bands,
                        include_duplicates=include_duplicates),
    )


def _compare_summaries(
    current_summary: dict[str, Any], baseline_summary: dict[str, Any]
) -> dict[str, Any]:
    changes = {}
    for label in SENTIMENT_LABELS:
        current_count = current_summary["sentiments"][label]
        baseline_count = baseline_summary["sentiments"][label]
        current_rate = (100 * current_count / current_summary["analyzed"]
                        if current_summary["analyzed"] else None)
        baseline_rate = (100 * baseline_count / baseline_summary["analyzed"]
                         if baseline_summary["analyzed"] else None)
        changes[label] = {
            "count_delta": current_count - baseline_count,
            "current_percent": round(current_rate, 2) if current_rate is not None else None,
            "baseline_percent": round(baseline_rate, 2) if baseline_rate is not None else None,
            "percentage_point_delta": (
                round(current_rate - baseline_rate, 2)
                if current_rate is not None and baseline_rate is not None else None
            ),
        }
    # Use the same percentages throughout a comparison, without changing
    # the standalone summary's historical zero convention for empty batches.
    return {
        "current": {
            **current_summary,
            "sentiment_percentages": {
                label: change["current_percent"] for label, change in changes.items()
            },
        },
        "baseline": {
            **baseline_summary,
            "sentiment_percentages": {
                label: change["baseline_percent"] for label, change in changes.items()
            },
        },
        "changes": changes,
        "notice": "Descriptive heuristic comparison; not statistical significance or a quality score.",
    }


def report_to_csv(report: dict[str, Any]) -> str:
    """Export label distributions from summarize_texts/compare_texts.

    Only fixed labels and numeric aggregates are exported. Source text and
    user-controlled file names are never written to spreadsheet cells.
    """
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    if "changes" in report:
        writer.writerow([
            "sentiment", "current_count", "baseline_count", "count_delta",
            "current_percent", "baseline_percent", "percentage_point_delta",
        ])
        for label in SENTIMENT_LABELS:
            change = report["changes"][label]
            writer.writerow([
                label, report["current"]["sentiments"][label],
                report["baseline"]["sentiments"][label], change["count_delta"],
                change["current_percent"], change["baseline_percent"],
                change["percentage_point_delta"],
            ])
    else:
        writer.writerow(["sentiment", "count", "percent"])
        for label in SENTIMENT_LABELS:
            count = report["sentiments"][label]
            percent = round(100 * count / report["analyzed"], 2) if report["analyzed"] else None
            writer.writerow([label, count, percent])
    return output.getvalue()


def cli_main(argv: Sequence[str] | None = None) -> int:
    """Print JSON summary or CSV distributions to stdout, errors to stderr."""
    parser = argparse.ArgumentParser(
        description="Summarize sentiment labels in a local JSON list of text samples"
    )
    parser.add_argument("input", help="UTF-8 JSON file containing strings, or - for stdin")
    parser.add_argument("--baseline", help="Compare with a UTF-8 JSON file, or - for stdin")
    parser.add_argument("--format", choices=("json", "csv"), default="json",
                        help="Output format (default: json); CSV exports label distributions")
    parser.add_argument("--evidence", action="store_true",
                        help="Include aggregate lexicon evidence categories (JSON only)")
    parser.add_argument("--length-bands", action="store_true",
                        help="Include aggregate word-count bands (JSON only)")
    parser.add_argument("--duplicates", action="store_true",
                        help="Include aggregate exact trimmed-text repetition counts (JSON only)")
    args = parser.parse_args(argv)
    if args.evidence and args.format == "csv":
        parser.error("--evidence requires JSON output")

    if args.length_bands and args.format == "csv":
        parser.error("--length-bands requires JSON output")

    if args.duplicates and args.format == "csv":
        parser.error("--duplicates requires JSON output")

    if args.input == args.baseline == "-":
        parser.error("Standard input can supply either input or baseline, not both")

    def summarize_source(source: str, role: str) -> dict[str, Any]:
        try:
            texts = read_texts(sys.stdin.buffer) if source == "-" else load_texts(Path(source))
            return summarize_texts(texts, include_evidence=args.evidence,
                                   include_length_bands=args.length_bands,
                                   include_duplicates=args.duplicates)
        except OSError as exc:
            # OSError's string may include the caller's local file path.
            parser.exit(2, f"Error: {role}: unable to read batch ({exc.strerror or 'I/O error'})\n")
        except (ValueError, TypeError) as exc:
            parser.exit(2, f"Error: {role}: {exc}\n")

    current = summarize_source(args.input, "input")
    summary = (
        _compare_summaries(current, summarize_source(args.baseline, "baseline"))
        if args.baseline is not None else current
    )

    if args.format == "csv":
        print(report_to_csv(summary), end="")
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(cli_main())
