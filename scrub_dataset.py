"""Find or remove dataset rows that contain personal data or live-looking credentials.

Rows are dropped whole and every other row is kept byte for byte. Findings are
reported by rule and row number only, never by value.

    python3 scrub_dataset.py --check FILE...
    python3 scrub_dataset.py --write FILE... [--extra-patterns PRIVATE_FILE]

--extra-patterns reads one regular expression per line, for names that must not
be written in this repository. Keep that file outside the repository.
"""

import argparse
import json
import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path

NIF_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
NIF = re.compile(r"(?<!\w)([XYZ]?)(\d{7,8})-?([A-Z])(?!\w)")
RULES = {
    "home_path": re.compile(r"borjafernandezangulo", re.IGNORECASE),
    "whatsapp_id": re.compile(r"\d{9,}(?:-\d+)?@(?:s\.whatsapp\.net|c\.us|g\.us|lid)\b"),
    "personal_email": re.compile(
        r"(?<![\w.+-])(?!user[\w.+-]*@)[\w.+-]+@(?:gmail|yahoo|hotmail|outlook|icloud|proton|protonmail)\.[a-z]{2,4}\b",
        re.IGNORECASE,
    ),
    "app_password": re.compile(r"PASSWORD\W{1,12}(?!xxxx)[a-z]{4}(?: [a-z]{4}){3}(?![a-z])"),
}


def has_spanish_id(text: str) -> bool:
    """Match a Spanish NIF or NIE only when its check letter is correct."""
    for prefix, digits, letter in NIF.findall(text):
        if len(digits) != (7 if prefix else 8):
            continue
        number = int({"": "", "X": "0", "Y": "1", "Z": "2"}[prefix] + digits)
        if NIF_LETTERS[number % 23] == letter:
            return True
    return False


def strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def reasons(line: str, extra: tuple[re.Pattern[str], ...] = ()) -> list[str]:
    """Return the names of the rules that a JSON row breaks."""
    text = "\n".join(strings(json.loads(line)))
    found = [name for name, pattern in RULES.items() if pattern.search(text)]
    if has_spanish_id(text):
        found.append("spanish_id")
    if any(pattern.search(text) for pattern in extra):
        found.append("extra")
    return found


def scan(path: Path, extra: tuple[re.Pattern[str], ...] = ()) -> tuple[list[bytes], dict[int, list[str]]]:
    """Split a JSONL file into the rows to keep and the rules broken by each other row."""
    kept: list[bytes] = []
    dropped: dict[int, list[str]] = {}
    with path.open("rb") as handle:
        for number, raw in enumerate(handle, 1):
            found = reasons(raw.decode("utf-8"), extra) if raw.strip() else []
            if found:
                dropped[number] = found
            else:
                kept.append(raw)
    return kept, dropped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="fail if any row breaks a rule")
    mode.add_argument("--write", action="store_true", help="rewrite each file without those rows")
    parser.add_argument("--extra-patterns", type=Path)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)

    extra: tuple[re.Pattern[str], ...] = ()
    if args.extra_patterns:
        lines = args.extra_patterns.read_text(encoding="utf-8").splitlines()
        extra = tuple(re.compile(line, re.IGNORECASE) for line in lines if line.strip())

    dirty = False
    for path in args.files:
        kept, dropped = scan(path, extra)
        counts: dict[str, int] = {}
        for found in dropped.values():
            for name in found:
                counts[name] = counts.get(name, 0) + 1
        print(f"{path}: {len(kept)} rows kept, {len(dropped)} rows matched {dict(sorted(counts.items()))}")
        if args.check and dropped:
            dirty = True
            print(f"  first matching rows: {sorted(dropped)[:10]}")
        if args.write and dropped:
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_bytes(b"".join(kept))
            os.replace(temporary, path)
    return 1 if dirty else 0


if __name__ == "__main__":
    sys.exit(main())
