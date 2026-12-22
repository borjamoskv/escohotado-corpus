# Collection index

The [reference snapshot](https://github.com/borjamoskv/escohotado-corpus/tree/a070cfc75cfb69f49286dccb75ec09fdf250f458) has 32 tracked assets in the scope below.

| Group | Paths | Files | Review before reuse |
| --- | --- | ---: | --- |
| Reading collection | `texts/` | 25 | Identify the edition, author, transcription source and permitted uses for each text. |
| Datasets | Root JSONL files and `data_mlx/` | 5 | Link each derived dataset to its inputs, transformations and applicable terms. |
| MLX adapter | `moskv1_mlx_adapters/` | 2 | Identify the base model revision, training inputs and applicable terms for the weights and configuration. |

## Reading the inventory

[ASSET_PROVENANCE.json](ASSET_PROVENANCE.json) records the source repository and commit. Each record gives the relative path, category, byte count and Git blob identifier. A Git SHA-1 blob ID includes Git's object header. It differs from a checksum of the raw file.

The optional `catalog_id` refers to an entry in the existing [work catalogue](manifest.json). The catalogue contains historical machine-specific paths. Use the relative paths in the inventory when locating assets.

A null `permission_evidence` means this inventory supplies no supporting record. The original source or specific usage rights may require additional review. Preserve the reference snapshot and document the basis for any updated permissions.

## Personal data

`moskv1_28792_master_sharegpt.jsonl` keeps its original name but no longer has all of its original rows. Rows with personal data, credentials or machine-specific home paths were removed whole. `dataset_health_report.json` describes the dataset before that removal.

[scrub_dataset.py](scrub_dataset.py) checks the committed datasets for home paths, WhatsApp identifiers, personal email addresses, Spanish identity numbers and Gmail app passwords. CI runs it through the tests. It is not a full anonymization: names, public posts and other identifying text can remain. Run it again after rebuilding a dataset with `prepare_master_dataset.py`.

## Updates

Review any new or changed assets independently before updating the inventory. Compare the new commit and per-file object IDs against a trusted Git checkout. Keep evidence of source and permissions separate from integrity checks. Historical reports describe their own runs and should be reproduced before quoting metrics for another snapshot.
