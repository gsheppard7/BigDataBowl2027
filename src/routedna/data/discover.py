"""File inventory, headers, and drill-name comparisons.

Nothing in this module writes to data/raw or prints row-level values.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from routedna.config import EXPECTED_FILES

# Tokens that show up in otherwise identical drill labels.
_ALIAS_DROP = {"ROUTE", "DRILL", "THE"}


@dataclass(frozen=True)
class FileInventory:
    name: str
    path: Path
    present: bool
    size_bytes: int | None


def inventory_files(
    raw_dir: Path, expected: tuple[str, ...] = EXPECTED_FILES
) -> list[FileInventory]:
    """Record which expected CSVs are present. Missing files are not an error."""
    rows: list[FileInventory] = []
    for name in expected:
        path = raw_dir / name
        if path.is_file():
            rows.append(
                FileInventory(name=name, path=path, present=True, size_bytes=path.stat().st_size)
            )
        else:
            rows.append(FileInventory(name=name, path=path, present=False, size_bytes=None))
    return rows


def read_header(path: Path) -> list[str]:
    """Read the CSV header with a quote-aware parser.

    ``play_description`` contains quoted line breaks, so a raw ``readline``
    is not a safe way to find the end of the first record on every file.
    The header itself is a single record.
    """
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise ValueError(f"{path} is empty") from exc
    if not header or any(name == "" for name in header):
        raise ValueError(f"{path} has a blank column name")
    if len(header) != len(set(header)):
        raise ValueError(f"{path} has duplicate column names")
    return header


def count_newlines(path: Path, chunk_size: int = 8_000_000) -> int:
    """Count raw newline bytes. Embedded breaks make this larger than the record count."""
    total = 0
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            total += chunk.count(b"\n")
    return total


def count_records(path: Path) -> int:
    """Count parsed CSV records, including the header."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        return sum(1 for _ in reader)


def compare_headers(observed: list[str], expected: list[str]) -> tuple[list[str], list[str]]:
    """Return ``(missing_expected, unexpected_observed)``. Order is preserved."""
    observed_set = set(observed)
    expected_set = set(expected)
    missing = [name for name in expected if name not in observed_set]
    unexpected = [name for name in observed if name not in expected_set]
    return missing, unexpected


def _alias_tokens(name: str) -> tuple[str, ...]:
    cleaned = name.upper().replace("-", "_")
    return tuple(part for part in cleaned.split("_") if part and part not in _ALIAS_DROP)


def suggest_drill_aliases(names: list[str]) -> list[dict[str, object]]:
    """Group drill labels that match after dropping filler tokens.

    The groups are suggestions. They are not written to ``drill_aliases.yaml``
    and they are not used to merge drills.
    """
    groups: dict[tuple[str, ...], list[str]] = {}
    for name in sorted(set(names)):
        if not name:
            continue
        groups.setdefault(_alias_tokens(name), []).append(name)
    suggestions: list[dict[str, object]] = []
    for tokens, members in sorted(groups.items(), key=lambda item: item[0]):
        if len(members) > 1 and tokens:
            suggestions.append(
                {
                    "normalized_tokens": list(tokens),
                    "observed_names": members,
                    "status": "UNVERIFIED",
                    "action": "not_applied",
                }
            )
    return suggestions
