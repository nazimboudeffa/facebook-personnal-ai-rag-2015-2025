"""Filtre les publications Facebook : suppression et remplacement d'éléments sensibles.

Les règles sont lues depuis filter_rules.txt.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path

DEFAULT_JSON = Path("data")
DEFAULT_RULES = Path("filter_rules.txt")

# ── Lecture du fichier de règles ──────────────────────────────────────────────


def load_rules(rules_path: Path) -> tuple[list[re.Pattern], list[re.Pattern]]:
    delete_patterns: list[re.Pattern] = []
    replace_patterns: list[re.Pattern] = []
    current_section: str | None = None

    for raw_line in rules_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line == "[delete]":
            current_section = "delete"
            continue
        if line == "[replace]":
            current_section = "replace"
            continue
        if current_section is None:
            continue

        # Ne décode que les échappements \uXXXX : un texte déjà encodé en UTF-8
        # (ex. "é") doit rester intact, sinon la règle devient "Ã©".
        line = re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda match: chr(int(match.group(1), 16)),
            line,
        )
        pattern = re.compile(re.escape(line), re.IGNORECASE)
        if current_section == "delete":
            delete_patterns.append(pattern)
        elif current_section == "replace":
            replace_patterns.append(pattern)

    return delete_patterns, replace_patterns


# ── Filtrage ──────────────────────────────────────────────────────────────────

_IPV4_RE = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")
_IPV6_CANDIDATE_RE = re.compile(
    r"(?<![0-9a-fA-F:])(?:[0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}(?![0-9a-fA-F:])"
)
_MENTION_RE = re.compile(r"@\[[^\]]*\]")


def _should_delete(entry: dict, delete_patterns: list[re.Pattern]) -> bool:
    title = entry.get("title", "")
    return any(p.search(title) for p in delete_patterns)


def _redact_ipv6(value: str) -> str:
    """Ne remplace que les vraies adresses IPv6 (pas les heures type 12:34:56)."""

    def replace(match: re.Match[str]) -> str:
        try:
            ipaddress.IPv6Address(match.group(0))
        except ValueError:
            return match.group(0)
        return "xxxxx"

    return _IPV6_CANDIDATE_RE.sub(replace, value)


def _redact_string(value: str, replace_patterns: list[re.Pattern]) -> str:
    result = _MENTION_RE.sub("xxxxx", value)
    for pattern in replace_patterns:
        result = pattern.sub("xxxxx", result)
    result = _IPV4_RE.sub("xxxxx", result)
    result = _redact_ipv6(result)
    return result


def _walk(obj, replace_patterns: list[re.Pattern]):
    if isinstance(obj, str):
        return _redact_string(obj, replace_patterns)
    if isinstance(obj, list):
        return [_walk(item, replace_patterns) for item in obj]
    if isinstance(obj, dict):
        return {key: _walk(val, replace_patterns) for key, val in obj.items()}
    return obj


# ── Pipeline ──────────────────────────────────────────────────────────────────


def process(
    entries: list[dict],
    delete_patterns: list[re.Pattern],
    replace_patterns: list[re.Pattern],
) -> list[dict]:
    cleaned = [e for e in entries if not _should_delete(e, delete_patterns)]
    cleaned = _walk(cleaned, replace_patterns)
    return cleaned


def input_paths(json_path: Path) -> list[Path]:
    if json_path.is_file():
        return [json_path]
    if json_path.is_dir():
        return sorted(
            path
            for path in json_path.glob("*.json")
            if not path.stem.endswith("_filtered")
        )
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description="Filtre les publications Facebook.")
    parser.add_argument(
        "--json",
        type=Path,
        default=DEFAULT_JSON,
        help="fichier JSON ou dossier contenant les exports (défaut : data/)",
    )
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    args = parser.parse_args()

    if not args.rules.exists():
        print(f"Fichier de règles introuvable : {args.rules}", file=sys.stderr)
        sys.exit(1)

    json_paths = input_paths(args.json)
    if not json_paths:
        print(f"Fichier ou dossier JSON introuvable : {args.json}", file=sys.stderr)
        sys.exit(1)

    delete_patterns, replace_patterns = load_rules(args.rules)
    print(
        f"Règles chargées : {len(delete_patterns)} suppression(s), "
        f"{len(replace_patterns)} remplacement(s)"
    )

    for json_path in json_paths:
        with json_path.open("r", encoding="utf-8") as f:
            entries = json.load(f)

        before = len(entries)
        cleaned = process(entries, delete_patterns, replace_patterns)
        after = len(cleaned)
        removed = before - after

        out_path = json_path.with_stem(json_path.stem + "_filtered")
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(cleaned, f, ensure_ascii=False, indent=2)

        print(
            f"{json_path.name} : avant {before} | après {after} | "
            f"supprimées {removed}"
        )
        print(f"Fichier écrit : {out_path}")


if __name__ == "__main__":
    main()
