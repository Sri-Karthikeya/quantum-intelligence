# My model evaluation record

I use this page to separate the results published by the model owner and Adaption from checks I made on the local data and experiments I have not run. I do not call a win rate an accuracy score, and I do not claim an independent benchmark result.

## Models

| Item | Base model | Published adapter |
|---|---|---|
| Model | [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | [Quantum Intelligence adapter](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q) |
| Architecture | Qwen3.5-4B | Qwen3.5-4B with a LoRA adapter |
| Training | Original pretrained checkpoint | SFT, as stated by the model owner |
| Adapter type | None | PEFT LoRA; the repository is an adapter, not a standalone merged 4B model |

## Published Hugging Face result

The model card at the inspected adapter snapshot reports a **33% science win rate**. The card describes an in-distribution holdout and a broader domain-specific evaluation, but the evidence available to me does not include the question count, prompts, full judging procedure, tie/loss breakdown, confidence interval, or a complete reproduction recipe.

| Source | Evaluation label | Published value | What I can say |
|---|---|---:|---|
| Public model card published by model owner | Science win rate | 33% | This is a model-owner-reported comparative win rate. It is not 33% accuracy and I have not independently reproduced it. |

I previously inspected the public card and repository files at adapter revision [`50c0ab4b2fc0b63cafd8b3106154a44cb2172e82`](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q/tree/50c0ab4b2fc0b63cafd8b3106154a44cb2172e82). On 2026-12-17 I could not refresh the card through the available live retrieval route. I therefore identify 33% as a claim from the inspected published snapshot, not a fresh live check made while editing this page.

## Adaption leaderboard record

My saved Adaption leaderboard record lists an entry for Sri Karthikeya. I tried to verify it again on 2026-12-17. The public [AutoScientist leaderboard](https://adaptionlabs.ai/auto-scientist-leaderboard) loaded, but the view I could access showed only its first ten rows. I could not retrieve the filtered record or match it to a live row, so I present the figures below as the snapshot I have on file, not as values I freshly confirmed today.

| Metric | Value in my saved Adaption snapshot | Evidence status |
|---|---:|---|
| Leaderboard position | 54 | Adaption platform record; current position not reverified |
| Task Win Rate | 65.2% | Adaption platform record; current value not reverified |
| Domain Win Rate | 33% | Adaption platform record; current value not reverified |
| Normalised Score | -0.65 | Adaption platform record; current value not reverified |
| Percentile | 22nd | Adaption platform record; current value not reverified |
| Dataset size shown | 51.8K → 86.8K | Adaption platform record; displayed values are rounded and current values not reverified |
| Alignment | No | Adaption platform record; current value not reverified |
| Dataset labels shown | `quantum_mutation_diagnosis`, `quantum_prompt_templates` | Adaption platform record and model-card labels; I do not have a run manifest connecting these names to my local candidate files |

The leaderboard's Task Win Rate, Domain Win Rate, Normalised Score, and percentile are separate platform metrics. I do not interpret 65.2% as factual accuracy across quantum questions, and I do not treat a negative normalised score as an accuracy percentage. The two published 33% figures are reported by different sources under different evaluation labels; without their full protocols, I do not assume they are the same experiment.

The model card reports 86,469 training rows. The Adaption snapshot displays 86.8K after adaptation. One value is an exact card claim and the other is a rounded leaderboard display. I cannot reconcile them without the run record and its row-count definition.

## Training configuration reported by the model owner

| Setting | Published value | Evidence label |
|---|---|---|
| Base model | `Qwen/Qwen3.5-4B` | Public model card published by model owner; adapter configuration also names this base model |
| Training method | SFT | Public model card published by model owner |
| Adapter | LoRA; PEFT task type `CAUSAL_LM` | Local adapter configuration verified at the inspected snapshot |
| LoRA rank / alpha / dropout | 32 / 64 / 0 | Local adapter configuration verified at the inspected snapshot |
| Epochs / learning rate | 3 / 0.0003 | Public model card published by model owner |
| Training rows | 86,469 | Public model card published by model owner |
| Dataset labels | `quantum_mutation_diagnosis`, `quantum_prompt_templates` | Public model card published by model owner |
| Training precision | BF16 mixed precision | Public model card published by model owner |
| Saved adapter precision | FP32 | Adapter file details and model-card statement at the inspected snapshot |
| Scheduler / warmup ratio / weight decay | Cosine / 0.05 / 0.01 | Values in my saved model-card notes; I could not refresh this section from the live card while editing this page |

The adapter file recorded at that snapshot was `adapter_model.safetensors`, 169,907,160 bytes (about 170 MB). It is not listed as quantized. The model repository's license metadata is `other`; I do not infer a separate Apache, MIT, or other adapter license from that field.

## How the local candidate data relates to this model

I separately prepared 1,824 source-context prompts, 800 Kaggle execution pairs, and 66,693 PQID quality-improvement candidates. I also kept 84,440 records in local evaluation candidate files. These counts and their checks are documented in [data preparation](DATA_PREPARATION.md).

The public model card names two Adaption dataset labels and reports 86,469 rows. I do not have an exported training manifest that maps those rows to my ten collected sources or to the three candidate groups above. The 84,440 local evaluation candidates were held out of those local candidate groups, but I cannot use that fact to claim they were excluded from the published model's training run.

## Independent evaluation status

I have not independently scored the published adapter against Qwen3.5-4B. I did not load model weights or run inference while preparing this repository. The app's short generation check, when I choose **Load model**, only checks whether the processor, adapter, and runtime can generate text; it is not a quality benchmark.

I have no independent accuracy, code-correctness, quantum-reasoning, or statistical-significance result to report. The model card does not provide enough information in the inspected evidence for me to reproduce its win rate. The leaderboard values above remain platform-reported values from my saved snapshot.

## What I need before I can publish an independent result

1. Freeze and record the exact adapter revision and base-model revision.
2. Obtain the Adaption run record and full training manifest so I can check which collected records were used and whether the local evaluation candidates overlap the run.
3. Define a fixed evaluation set, prompt format, generation settings, comparison baseline, and judging procedure before running either model.
4. Report the number of examples, per-task results, failures, ties, and uncertainty alongside any win rate. Keep execution classification, source-grounded quantum QA, and code correctness as separate tasks.
5. Run both models on the same examples, retain predictions and evaluator records, and publish the scripts and hashes needed to reproduce the result.

These are future steps, not completed experiments. I will only add independent scores after I have run and recorded them.

## Evidence labels and references

- **Local artifact verified** — I checked the local source or adapter artifact for the stated field, count, or relationship.
- **Public model card published by model owner** — the model owner states the value on Hugging Face; it is not an independently reproduced result.
- **Adaption platform record** — the value appears in my saved leaderboard snapshot. I could not refresh the target row from the live page on 2026-12-17.
- **Derived calculation** — I calculated the value from published or locally checked counts.
- **Not independently verified** — I do not have an independent experiment, complete training manifest, or evidence sufficient to reproduce the claim.

References: [adapter card](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q), [inspected adapter revision](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q/tree/50c0ab4b2fc0b63cafd8b3106154a44cb2172e82), [Qwen3.5-4B base model](https://huggingface.co/Qwen/Qwen3.5-4B), [Adaption AutoScientist leaderboard](https://adaptionlabs.ai/auto-scientist-leaderboard?domain=technology&q=karthikeya).
