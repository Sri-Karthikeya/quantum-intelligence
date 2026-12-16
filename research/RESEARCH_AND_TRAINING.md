# Research and training evidence

The parent workspace contains prepared quantum datasets, cleaning reports, and candidate adaptation files. This Git repository intentionally contains none of those records. The available workspace evidence documents preparation and validation, but it does not establish which data was used to train the published Hugging Face adapter.

The project's local audit reported 800 Kaggle quantum execution classification rows, 66,693 PQID quality-improvement candidates, and 1,824 context-only prompt records in a separate `ready_to_train/` file. These counts describe locally prepared artifacts only. They are not the adapter's training manifest. PQID candidates remain quality-improvement candidates and are not approved direct SFT data. The separate 1,824-row file contains context inputs and is not proof of completed model training.

The adapter's owner-supplied card details state SFT, three epochs, learning rate 0.0003, and 86,469 training rows. This build did not retrieve the Hub card, inspect a training manifest, reproduce those values, or run model inference. The live UI fetches the current public card and displays the owner-provided information with provenance.

See [data preparation notes](DATA_PREPARATION.md), [source terms](SOURCES_AND_LICENSES.md), and [evaluation status](EVALUATION.md).
