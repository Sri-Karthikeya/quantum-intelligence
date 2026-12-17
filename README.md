# Quantum Intelligence

I built Quantum Intelligence as a local chat app for quantum-computing questions. It has a Next.js interface and a FastAPI service. The service reads public model information without downloading weights; I choose **Load model** when I want it to fetch and load the model.

The published adapter is [karthikeya1212/adaption_quantum_mutation_diagnosis_q](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q). The project also links to my [Kaggle Quantum Prompt dataset](https://www.kaggle.com/datasets/pallasrikarthikeya/adaption-quantum-mutation-diagnosis-quantum-prompt?select=kaggle-dataset-cover.png); this is a dataset page, not a model artifact. The app reads the adapter's base model and PEFT settings from its repository configuration. It does not silently switch to another model if loading fails.

## How I got here

I collected and reviewed ten quantum-data sources, then separated material by what I could support with local source and license evidence. I made three distinct Adaption candidate sets so that generated completions, direct SFT examples, and PQID quality improvement would not be mixed together.

| Prepared set | Rows | How I intend to use it | What the count means |
|---|---:|---|---|
| Source-context prompts | 1,824 | Generate completions with Adaption Adaptive Data | Prompts and contexts only; generated answers still need review. |
| Kaggle execution examples | 800 | Direct SFT candidate data | Original labels and measurements retained: `0 = stable` (121 rows), `1 = crashed` (679 rows). |
| PQID examples | 66,693 | Adaption Improve Data Quality | License-selected prompt/completion/context candidates. All remain `review_required`; this is not SFT approval. |
| Kept-aside evaluation candidates | 84,440 | Possible future evaluation | Not included in these three Adaption candidate files. I do not have the published run's training manifest to prove whether it used any of these records. |

I kept source records, notices, attribution, and review data outside this public app repository. The local validation report covered 20 JSONL files and 222,544 rows across those files; that is an artifact total, not a count of unique examples. All 20 parsed, and the report found no exact duplicate records within any one file. See [how I prepared the data](research/DATA_PREPARATION.md) and [how I reviewed the ten sources](research/SOURCES_AND_LICENSES.md) for the decisions and counts.

I used Adaption AutoScientist for the run that produced the published adapter. Its public model card reports SFT on 86,469 rows and lists `quantum_mutation_diagnosis` and `quantum_prompt_templates` as the training datasets. The local candidate files above are separate; I do not have a manifest connecting them to the published run. I explain that distinction in [my research and training notes](research/RESEARCH_AND_TRAINING.md).

## Model and published evaluation

| Item | Published or checked information |
|---|---|
| Base model | `Qwen/Qwen3.5-4B` |
| Adapter | PEFT LoRA, rank 32, alpha 64, dropout 0 |
| Training method | SFT; 3 epochs; learning rate 0.0003, as stated on the model card |
| Training rows | 86,469, as stated on the model card |
| Adapter file | `adapter_model.safetensors`, 169,907,160 bytes; saved adapter weights are FP32 |
| Repository license metadata | `other`; I do not infer a separate adapter license from that value |
| Model-card evaluation claim | 33% science win rate; this is a comparative result reported by the model owner, not 33% accuracy |

My [evaluation notes](research/EVALUATION.md) separate the model card's claims, the Adaption figures in my saved leaderboard snapshot, locally checked data counts, and results I have not independently reproduced. The adapter is experimental research software. It is not a clinically validated diagnostic system.

## What is in this repository

```text
backend/       FastAPI service, model metadata inspection, lazy adapter loading
frontend/      Next.js chat and model information panel
docs/          Local setup, API, model loading, licensing, and Space instructions
research/      My data-preparation, source-review, training, and evaluation notes
scripts/       Local development launchers
```

I have not included datasets, model checkpoints, caches, or credentials in this repository. The root Apache-2.0 license covers my original application code only; it does not license the model, its base model, or collected datasets. See [licensing and attribution](docs/LICENSING.md).

## Run it on my computer

I use Python 3.11, Node.js 20.9 or newer, and npm. The launch scripts create their environments with Python 3.11. From the project root:

```powershell
.\scripts\start-local.ps1
```

On macOS or Linux:

```bash
bash ./scripts/start-local.sh
```

The app opens at `http://localhost:3000`; the API listens at `http://localhost:8000`. The launcher installs the small API and UI dependencies. It does not install PyTorch or download model weights. To load the model, I first install a PyTorch build for my machine and then install `backend/requirements-model.txt`. I open **Model information** and choose **Load model weights**. The full Qwen base model needs substantially more storage and memory than the adapter file alone.

I keep the API and frontend setup in [local setup](docs/LOCAL_SETUP.md), the route list in [API reference](docs/API.md), and the model-loading details in [model inspection and loading](docs/MODEL_INSPECTION_AND_LOADING.md). To host the API in a Docker Space while keeping the frontend local, I follow [the Space guide](docs/DEPLOYMENT.md).

## Development history

1. I collected ten quantum-data sources and recorded their provenance and license evidence.
2. I reviewed the material and held out sources whose corpus terms were unresolved, including the prepared MQT Bench and QASMBench circuit examples.
3. I kept context-only prompts, completed Kaggle examples, PQID quality candidates, and evaluation candidates in separate groups.
4. I prepared the three Adaption candidate sets and checked their structure and counts. I did not treat the PQID review status as approval for SFT.
5. I used Adaption for the published model run recorded on the Hugging Face card, then built this app to inspect that adapter and load it only on request. My local source audit does not establish that every candidate set was used in that run.

The detailed chronology, evidence labels, and evaluation limits are in [research and training](research/RESEARCH_AND_TRAINING.md) and [evaluation](research/EVALUATION.md).
