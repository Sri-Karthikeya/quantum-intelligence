# How I collected, reviewed, and prepared the data

I started by collecting ten sources of quantum-computing data and examples. I then checked what each source contained, recorded the available license and provenance evidence, and separated material by intended use. The source decisions are in [my source review](SOURCES_AND_LICENSES.md); the row counts and selection rules are in [my data-preparation notes](DATA_PREPARATION.md).

## Development history

| Step | What I did | Evidence and result |
|---|---|---|
| 1. Collected sources | I gathered Kaggle quantum execution records, a quantum-circuit-learning replication archive, PQID, QCV-Dataset, MQT Bench, QASMBench, Qiskit tutorials, PennyLane demos, Cirq examples, and Microsoft QuantumKatas. | Ten source collections are listed in the local source register. I recorded snapshot identity where available and noted where no commit or version pin was present. |
| 2. Reviewed terms and provenance | I checked the available source licenses, notices, attributions, and record metadata. I kept PQID's exact row-level terms and did not treat a tool's software license as automatic permission for every generated circuit. | The prepared MQT Bench and QASMBench circuit examples remain out of the Adaption handoff while their corpus terms are unresolved. PQID remains `review_required`. |
| 3. Separated data by use | I split source-context prompts, completed Kaggle examples, PQID quality candidates, and evaluation candidates into separate groups. | The final Adaption handoff contains 1,824 context-only prompts, 800 Kaggle instruction pairs, and 66,693 PQID quality-improvement candidates. The 84,440 local evaluation candidates are kept out of those three handoff files. |
| 4. Cleaned and checked records | I kept source IDs and source labels traceable, removed 48 visibly unfinished PQID code-stub answers from the selected quality file, and left the other heuristic flags for review. | The local validator reported 20 JSONL files and 222,544 rows across those files, with all files parsed and zero exact duplicate records within each file. This total can count the same underlying source material in more than one artifact. |
| 5. Used Adaption and published the model | I used Adaption AutoScientist for the run that produced the adapter I published on Hugging Face. | My public model card reports 86,469 training rows, SFT, 3 epochs, and learning rate 0.0003. The local audit does not contain a run manifest that maps the three final handoff files to those 86,469 rows, so I do not claim they are the exact training data. |
| 6. Built the app | I built a local Next.js interface and FastAPI service to inspect model metadata and load the declared adapter only after I choose **Load model**. | Metadata inspection does not fetch the model weights. No model weights or local datasets are included in this repository. |

## What I know about the published training run

The [Hugging Face model repository](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q) identifies `Qwen/Qwen3.5-4B` as the base model and describes a LoRA SFT run. Its card lists the datasets `quantum_mutation_diagnosis` and `quantum_prompt_templates`. The available published details are summarized below; the full evaluation record is in [my evaluation notes](EVALUATION.md).

| Field | Value reported by the model owner |
|---|---|
| Training method | Supervised fine-tuning (SFT) |
| Adapter | LoRA, rank 32, alpha 64, dropout 0 |
| Training rows | 86,469 |
| Epochs | 3 |
| Learning rate | 0.0003 |
| Training precision | BF16 mixed precision |
| Saved adapter precision | FP32 |
| Dataset labels on the card | `quantum_mutation_diagnosis`, `quantum_prompt_templates` |

These are model-owner claims from the published card, not a training run I independently reproduced. My local curated files have separate purposes and counts. Without the run manifest, I cannot say which local records were uploaded to Adaption or whether the platform changed, augmented, or removed records during processing.

## Local preparation counts

| Candidate group | Count | My handling |
|---|---:|---|
| Source-context prompts | 1,824 | Intended for Adaption completion generation. They have no completion yet. |
| Kaggle execution pairs | 800 | Kept as direct SFT candidates with original measurements and labels. The source training split contains 679 crashed and 121 stable labels. |
| PQID quality candidates | 66,693 | Intended for Improve Data Quality only. Every row remains `review_required`; I have not approved this set for SFT. |
| Evaluation candidates | 84,440 | Kept separate from the three handoff groups: 200 Kaggle execution records, 42,018 PQID test rows, and 42,222 PQID validation rows. |

The local data validator marked its audit as passed. That verifies the checked local file structures and reconciliations; it does not verify that the model's published training run used these files, that every completion is correct, or that Adaption's reported evaluation can be reproduced.

## My evidence labels

- **Local artifact verified** — I checked the available local files or the associated validation report for the stated count, field, or relationship.
- **Public model card published by model owner** — the model owner states this information on the Hugging Face card; I have not independently reproduced the training run.
- **Adaption platform record** — a metric attributed to the AutoScientist leaderboard, with the snapshot date and refresh status stated alongside it.
- **Derived calculation** — I calculated the value from stated counts, such as `42,018 + 42,222 + 200 = 84,440`.
- **Not independently verified** — the evidence available to me does not establish the claim through an independent experiment or complete training manifest.

I do not include the collected data rows or model weights in this app repository. The data and notices remain with the local research collection; this public project contains the application code and the release notes needed to explain my process.
