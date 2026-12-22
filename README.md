# Escohotado corpus

This repository combines a Spanish-language reading collection with Python tools for text search, dataset preparation and MLX experiments. The collection includes texts associated with Antonio Escohotado and research notes from the C5 project.

[Collection index](INDEX.md) · [Asset inventory](ASSET_PROVENANCE.json) · [Workflow runs](https://github.com/borjamoskv/escohotado-corpus/actions/workflows/ci.yml)

## Search locally

From the repository root, use Python 3.10 or later. The search tool uses only the standard library.

```sh
python3 escota_search.py "termodinámica"
```

Search ignores case and accents and returns up to five matching lines per text. Results are excerpts from the local files. Check the original edition before quoting or attributing a passage.

## Verify the committed assets

Run these commands in a Git checkout.

```sh
python3 verify_assets.py
python3 -m unittest discover -s tests -p 'test_*.py'
```

The check compares the tracked assets at HEAD with the inventory in this checkout. It reports added, removed and changed paths without printing file contents. It does not evaluate uncommitted changes, sample quality, model behavior or redistribution permissions. The tests use synthetic files and require no network or model downloads.

## Reuse and attribution

See [LICENSE](LICENSE) for the MIT terms covering the software. Review the source texts, derived datasets and model adapters separately. The inventory records their Git provenance. It does not establish that any particular edition, training record or model weight is cleared for reuse.

Before distributing an asset, record the source edition or model revision, applicable terms, permitted uses and supporting evidence. See [INDEX.md](INDEX.md) for what remains unknown.
