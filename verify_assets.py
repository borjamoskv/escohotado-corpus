"""Check the inventory against tracked asset blobs without opening their contents."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = "borjamoskv/escohotado-corpus"


def asset_kind(path: str) -> str | None:
    if path.startswith("texts/"):
        return "source_text"
    if path.startswith("moskv1_mlx_adapters/"):
        return "adapter"
    if path.startswith("data_mlx/") or path.lower().endswith((".jsonl", ".safetensors")):
        return "dataset"
    return None


def tracked_assets(root: Path) -> dict[str, tuple[int, str]]:
    tree = subprocess.check_output(
        ["git", "ls-tree", "-r", "-l", "-z", "--full-tree", "HEAD"], cwd=root
    )
    result = {}
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        path = raw_path.decode()
        if not asset_kind(path):
            continue
        mode, kind, oid, size = meta.decode().split()
        if (mode, kind) != ("100644", "blob"):
            raise ValueError(f"Unexpected asset type or mode at {path}")
        result[path] = (int(size), oid)
    return result


def verify(document: dict, actual: dict[str, tuple[int, str]]) -> int:
    if document.get("schema_version") != 1 or document.get("repository") != REPO:
        raise ValueError("Invalid inventory schema or repository")
    if not re.fullmatch(r"[a-f0-9]{40}", document["reference_commit"]):
        raise ValueError("Invalid reference commit")
    expected = {}
    for record in document["assets"]:
        path = record["path"]
        kind = asset_kind(path)
        if not kind or kind != record["kind"] or path in expected:
            raise ValueError(f"Unexpected category or duplicate entry at {path}")
        if type(record["bytes"]) is not int or record["bytes"] < 0:
            raise ValueError(f"Invalid asset size at {path}")
        if not re.fullmatch(r"[a-f0-9]{40}", record["git_blob_sha1"]):
            raise ValueError(f"Invalid object ID at {path}")
        expected[path] = (record["bytes"], record["git_blob_sha1"])
    if not expected:
        raise ValueError("Empty inventory")
    changes = []
    for path in sorted(expected.keys() | actual.keys()):
        if path not in expected:
            changes.append(f"Added: {path}")
        elif path not in actual:
            changes.append(f"Missing: {path}")
        elif actual[path] != expected[path]:
            changes.append(f"Changed: {path}")
    if changes:
        raise ValueError("\n".join(changes))
    return len(expected)


def main() -> int:
    try:
        document = json.loads((ROOT / "ASSET_PROVENANCE.json").read_text(encoding="utf-8"))
        count = verify(document, tracked_assets(ROOT))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as err:
        print(f"Inventory check failed: {err}", file=sys.stderr)
        return 1
    print(f"Matched {count} committed assets against the inventory.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
