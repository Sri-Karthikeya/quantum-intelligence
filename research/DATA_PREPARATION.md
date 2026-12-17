# How I prepared the Adaption data

I kept the ten sources separate while I reviewed what each one contained. I prepared three candidate groups for different Adaption workflows and kept the evaluation candidates outside those groups. The source license decisions are in [my ten-source review](SOURCES_AND_LICENSES.md).

## Final Adaption candidate groups

| Candidate group | Rows | Fields and source content | Intended workflow | Review status |
|---|---:|---|---|---|
| Source-context prompts | 1,824 | Prompt and source context; no completion | Adaptive Data completion generation | New completions need review against their source context. |
| Kaggle execution examples | 800 | Measurements, original binary target, and traceable source ID | Direct instruction SFT | Features and labels matched to the 800 source training rows. The labels do not establish physical validity. |
| PQID examples | 66,693 | Original prompt, completion, context, and record ID | Improve Data Quality | Every source row remains `review_required`; this is not SFT approval. |

The 84,440 evaluation candidates are kept separate: 200 Kaggle test examples, 42,018 PQID test examples, and 42,222 PQID validation examples. These were held out of the local candidate files. I do not have the published model run's complete training manifest, so I cannot confirm that they were excluded from the run that produced the public adapter.

## What I kept from each source

| Source | Local material I checked | Selected candidate records | What I decided |
|---|---|---:|---|
| [Kaggle Quantum execution data](https://www.kaggle.com/competitions/quantum/data) | `train.csv` (800 rows) and `test.csv` (200 rows) | 800 direct SFT candidates | I kept every training row and its target. The source target mapping is `0 = stable` and `1 = crashed`: 121 stable and 679 crashed. I kept all 200 test rows out of the candidate files. |
| [Quantum circuit-learning replication archive](https://doi.org/10.57903/UJ/KUPS20) | Seven archive members; archive hash recorded in the local validation report | 4 context prompts | I selected four concise task contexts. I did not turn long numeric arrays into prompts. |
| [PQID](https://huggingface.co/datasets/Elias-Abebe-Gasparini/PQID) | 422,580 records across the local public-release splits; 338,340 training records | 66,693 quality candidates | I retained 66,873 training records for review, selected exact license IDs, and removed 48 unfinished code-stub answers from that selection. The 84,240 validation/test records stayed out of the candidate file. |
| [QCV-Dataset](https://huggingface.co/datasets/QuantBlockchain/qcv-dataset) | 139 annotated circuit cases; 132 completed pairs | 139 context prompts | I used the circuit cases as context for completion generation. I kept the 132 existing prompt/completion pairs out pending semantic review. |
| [MQT Bench](https://github.com/munich-quantum-toolkit/bench) | 75,709 QASM files; 77 representative contexts prepared | 0 | I held out the 77 prepared examples because the available MIT license for the generator does not settle the terms for the full local circuit corpus. |
| [QASMBench](https://github.com/pnnl/QASMBench) | 254 circuits; 209 contexts were small enough to prepare | 0 | I held out all 209 prepared examples while the local license and third-party circuit terms remain unresolved. The remaining 45 circuits were too large for the prepared contexts. |
| [Qiskit tutorials](https://github.com/Qiskit/qiskit-tutorials) | 27 cleaned source records and notebook sections | 186 context prompts | I added 159 bounded notebook sections to the eligible cleaned records. The archived snapshot has no pinned source commit, so I kept the snapshot caveat and third-party notice checks. |
| [PennyLane demos](https://github.com/PennyLaneAI/demos) | 226 cleaned demos and metadata records | 399 context prompts | I added 178 bounded code-unit explanations. Five contexts above 50,000 characters did not enter the handoff. |
| [Cirq](https://github.com/quantumlib/Cirq) | 153 cleaned records plus notebook and Python examples | 641 context prompts | I added 458 notebook sections and 31 bounded code-unit explanations. One oversized context stayed out. |
| [Microsoft QuantumKatas](https://github.com/microsoft/QuantumKatas) | 111 cleaned records, Q# tasks, and tutorials | 455 context prompts | I added 304 source-anchored Q# exercise prompts and 41 completed tutorial sections. One oversized workbook context stayed out. I held the 33 existing Q# answer pairs because they had not been compiled. |

The context-prompt count is `4 + 139 + 186 + 399 + 641 + 455 = 1,824` (**Derived calculation**). MQT Bench and QASMBench have zero rows in the final candidate groups.

## Fields I kept in each candidate group

| Candidate group | Model-facing or workflow fields | Provenance handling |
|---|---|---|
| Source-context prompts | `prompt`, `context` | The context is retained for grounded completion generation. Source path/member, version, license, attribution, and record anchor remain available as provenance. |
| Kaggle execution examples | `prompt`, `completion`; the prompt uses qubit count, circuit depth, gate error rate, decoherence time, chip temperature, and run day | I keep the original row ID in metadata, outside the prompt. `completion` is the original numeric target. The CSV's numeric labels are mapped as `0 = stable`, `1 = crashed`. |
| PQID examples | `prompt`, `completion`, `context`, `record_id` | I kept the original prompt, completion, and context unchanged. `record_id` links back to the canonical review record; it is not model context. License and attribution evidence stays in the canonical source records. |

I kept all 800 Kaggle training rows despite the 679/121 class imbalance. In the AutoScientist create options I reviewed during preparation, I found no class-weighted loss or balanced-sampling setting; weight decay is a parameter penalty, not a class weight. I did not delete, duplicate, or synthesize examples. The label names `stable` and `crashed` follow the source mapping; the source CSV itself has numeric targets and does not independently establish the hardware meaning of each label.

## PQID selection and review

The canonical PQID training review set has 66,873 rows. The first license selection retained 66,741 records with these exact identifiers:

| License | Rows in selected set |
|---|---:|
| MIT | 61,027 |
| Apache-2.0 | 5,546 |
| BSD-3-Clause | 88 |
| CC0-1.0 | 68 |
| CC-BY-4.0 | 12 |
| **Total selected** | **66,741** |

I then removed 48 Apache-2.0 answers that were visibly unfinished code stubs such as `# your code here` or `# insert code here`. The final 66,693-row candidate has MIT 61,027, Apache-2.0 5,498, BSD-3-Clause 88, CC0-1.0 68, and CC-BY-4.0 12. The 132 GPL/LGPL/AGPL/EPL records were not included in this candidate. They remain in the review set for separate terms handling.

Each final row retains its original `prompt`, `completion`, `context`, and `record_id`. A local comparison found exact content matches to the canonical records and no duplicate prompt/completion/context triples. The file has 1,527 empty context strings; I kept those as source values rather than filling them in. A separate scan flagged 149 placeholder-like examples and nine rows without a detected quantum keyword signal. I did not treat those heuristic flags as proof of an error, and I did not remove them automatically. Every row remains `review_required` and needs source and answer review before any SFT use.

The 48 code stubs were the only records I removed from the exact-license selection. The local review did not independently reproduce source answers, execute every code sample, or determine whether each source license permits every intended use. The [PQID audit](SOURCES_AND_LICENSES.md#pqid) explains those limits.

## Local validation results

The local validation report recorded:

| Check | Result |
|---|---:|
| JSONL files parsed | 20 of 20 |
| Rows across those JSONL files | 222,544 |
| JSONL parse errors | 0 |
| Exact duplicate records within individual files | 0 |
| CSV files checked | 6 of 6 |
| Overall validation status | Passed |

The 222,544 figure sums rows across different artifacts and is not a unique-record count. Some source material appears in both preparation and handoff artifacts. The validator also checked source IDs, selected PQID metadata, Kaggle row/label alignment, held-out separation in the local preparation, and recorded file hashes. These checks describe the local artifacts; they do not prove which rows Adaption received for the published model run.

## Evidence labels

- **Local artifact verified** — I checked the local file or validation report for this count or content match.
- **Derived calculation** — I calculated the figure from the row counts shown here.
- **Not independently verified** — the source answer, physical meaning, published training manifest, or platform result has not been independently reproduced.

I have not copied these datasets into this public application repository. It contains my application code and notes, not the collected source records or their full audit files.
