# My ten-source review

I collected these ten quantum-data sources, checked the local snapshots and license evidence I had, and recorded what I selected for the Adaption candidates. The status below applies to the material I reviewed; it is not blanket permission to redistribute every source, upload every row, or publish a model trained on it.

## Source register

| Source | Local identity and count checked | License evidence and my decision | Prepared material |
|---|---|---|---|
| [Kaggle Quantum execution data](https://www.kaggle.com/competitions/quantum/data) | `train.csv` has 800 rows and `test.csv` has 200. No version or commit was present in the local copy. | The downloaded export was identified as CC0. I kept competition rules separate from the export license. | All 800 train rows became direct SFT candidates; all 200 test rows stayed in the local evaluation group. |
| [Quantum circuit-learning replication data](https://doi.org/10.57903/UJ/KUPS20) | Local archive identified as RODBUK version 2.0, published 2026-03-20. Its recorded SHA-256 is `3082a6bec5730f6dc280262588433926d0da539449c9b37d2f177b7b44267d99`. | CC0 was identified for the archive. I kept the dataset and paper citation with the prepared records. | Seven archive members were reviewed; four concise context prompts were selected. |
| [PQID](https://huggingface.co/datasets/Elias-Abebe-Gasparini/PQID) | Public license-valid release v1.0.2. The local train, validation, and test splits contain 422,580 rows in total. | Terms are mixed and row-specific. I retained each exact source license and attribution. PQID records remain `review_required`; the selected file is for Improve Data Quality review, not SFT approval. | 66,873 train rows were kept for review. Exact license selection produced 66,741 rows; 48 unfinished code stubs were removed, leaving 66,693 candidates. |
| [QCV-Dataset](https://huggingface.co/datasets/QuantBlockchain/qcv-dataset) | Local directory label says v2.1.1, while its embedded citation identifies dataset v2.0, released 2026-04-30. There was no Git metadata to resolve that difference. I checked 139 annotated circuit cases and 132 existing pairs. | MIT license and citation files were present. I retained attribution and the version discrepancy. | 139 contexts entered completion preparation. I kept the 132 existing prompt/completion pairs out pending semantic review. |
| [MQT Bench](https://github.com/munich-quantum-toolkit/bench) | I inventoried 75,709 QASM files. Headers identify MQT Bench 1.1.0, generated 2024-03-17 with Qiskit 1.0.2; the corpus had no source commit. | The generator's MIT license does not by itself establish terms for every generated circuit in this corpus. I left all 77 prepared examples out of the handoff pending evidence about corpus scope. | None in the final Adaption candidate groups. |
| [QASMBench](https://github.com/pnnl/QASMBench) | The local README identifies benchmark v1.4. The copy had a LICENSE and NOTICE but no source commit. I counted 254 circuits. | The local grant covers software and associated documentation; the README also credits third-party circuit sources. I could not establish the terms for the complete circuit collection. | I left all 209 prepared contexts out. The other 45 circuits were too large for the prepared contexts. |
| [Qiskit tutorials](https://github.com/Qiskit/qiskit-tutorials) | Archived repository snapshot with no pinned commit. I checked 27 cleaned records and notebook material. | Apache-2.0 license was present. I retained the snapshot caveat and the need to check third-party notebook sources. | 186 context prompts were selected, including 159 bounded notebook sections. |
| [PennyLane demos](https://github.com/PennyLaneAI/demos) | Archived demos snapshot with no pinned commit. I checked 226 demos and metadata records. | Apache-2.0 applies to the demos. A separate BSD-3-Clause notice covers `custom_directives.py`; no prepared record identifies that utility as its source. | 399 context prompts were selected. Five oversized contexts were left out. |
| [Cirq](https://github.com/quantumlib/Cirq) | The local citation identifies Cirq 1.7.0, dated 2026-06-29; there was no commit metadata. I checked 153 cleaned records plus notebook and Python examples. | Root and component Apache-2.0 notices were present. I kept the citation and the need to check separately marked third-party material. | 641 context prompts were selected; one oversized context was left out. |
| [Microsoft QuantumKatas](https://github.com/microsoft/QuantumKatas) | Archived repository snapshot with no pinned commit. I checked 111 cleaned records, Q# tasks, and tutorials. | MIT license and `NOTICE.txt` were present. I kept the NOTICE requirement with the source material. | 455 context prompts were selected. I held the 33 existing Q# answer pairs because they had not been compiled. |

The 1,824 selected context prompts come from the replication archive, QCV-Dataset, Qiskit, PennyLane, Cirq, and QuantumKatas. MQT Bench and QASMBench are absent from the final handoff because I could not settle the scope of the circuit-data terms from the evidence available to me.

## PQID

The upstream PQID v1.0.2 release publishes an attribution manifest grouped by repository, exact license, and publisher category. My local source splits matched all 1,819 manifest groups and all 422,580 row counts. Every local `original_url` resolved under its recorded repository. The manifest does not contain per-record hashes or IDs, so this is an aggregate repository/group reconciliation, not a byte-for-byte comparison with the complete upstream JSONL files.

I retained the publisher's [v1.0.2 attribution manifest](https://huggingface.co/datasets/Elias-Abebe-Gasparini/PQID/blob/aa5b8d7/release/pqid_v1_license_valid_attribution_manifest.csv) and [v1.0.2 summary](https://huggingface.co/datasets/Elias-Abebe-Gasparini/PQID/blob/137f6c0/release/pqid_v1_license_valid_summary.json) with the local research evidence.

| Review fact | Count |
|---|---:|
| Local public-release rows across train, validation, and test | 422,580 |
| Training rows retained for review | 66,873 |
| Training rows rejected by the earlier source filter | 271,467 |
| Training rows lacking required source code/context | 261,810 |
| Training rows without a detected quantum relevance signal | 9,657 |
| Exact license selection before code-stub removal | 66,741 |
| Final Improve Data Quality candidate after removing unfinished code stubs | 66,693 |
| PQID rows approved for SFT by this review | 0 |

The 66,873 review rows map to 1,819 publisher groups: 66,737 in the publisher's permissive category, 122 in its copyleft category, and 14 in its other category. These publisher categories do not replace the exact license labels or settle use-specific obligations. In the final 66,693-row quality candidate, the retained identifiers are MIT (61,027), Apache-2.0 (5,498), BSD-3-Clause (88), CC0-1.0 (68), and CC-BY-4.0 (12). The source review still applies to every record.

On 2026-12-15, a structural and heuristic scan of all 66,873 review rows found 0 empty prompts, 0 empty completions, 1,587 empty contexts, 0 missing required provenance fields, 149 placeholder-like heuristic flags, 9 rows without a detected quantum keyword signal, 0 exact prompt/completion duplicates, and 0 Python fenced-code answers. These are screening results. I did not independently reproduce the source answers, execute every code sample, or resolve all source terms. All rows stay `review_required`.

The source file's existing labels include 65,331 `validated` rows and 1,542 rows with source-validation errors or missing circuits. Those labels were not independently reproduced and do not certify answer correctness. I did not restore any rejected row: a local source-path and quoted-code recovery check found possible matches but no matching source commit and full-context hash.

## How I use the evidence labels

- **Local artifact verified** means I checked a file or report in the local research collection.
- **Public model card published by model owner** means the model owner states the value on Hugging Face; it does not mean I reproduced it.
- **Adaption platform record** means a value was reported by the AutoScientist leaderboard; the evaluation document identifies the snapshot date and whether I could refresh it.
- **Derived calculation** means I calculated a number from the counts shown here.
- **Not independently verified** means I do not have an independent experiment or source record that establishes the claim.

The license and provenance evidence supports the decisions in this register only. It does not grant rights beyond the source terms, approve a training run, or establish a license for the published adapter. See [my licensing notes](../docs/LICENSING.md) and [my evaluation notes](EVALUATION.md).
