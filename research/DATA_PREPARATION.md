# Dataset preparation summary

The cleaned dataset files remain in the parent workspace and are excluded from this application repository. The following figures are carried over from that workspace's validation reports; they describe prepared candidate files, not data confirmed in the published adapter.

| Artifact in parent workspace | Recorded count | Intended use | Status |
|---|---:|---|---|
| Kaggle quantum execution direct SFT candidates | 800 | Stable/crashed execution classification | Source-matched candidate set; no proof of model training |
| PQID adaptation inputs | 66,693 | Improve Data Quality workflow | Original prompt/completion/context retained; candidate only, not SFT-approved |
| Context-only adaptation input records | 1,824 | Context or completion experiments | Separate input file; no training run confirmed |

The source values, attribution, and licenses live with the source register and reports in the original workspace. This repository does not redistribute these rows. See that workspace's `training_data/reports/OUTPUT_VALIDATION.json`, `training_data/ADAPTION_UPLOAD_GUIDE.md`, and `training_data/LICENCES_AND_SOURCES.md` for the detailed evidence.
