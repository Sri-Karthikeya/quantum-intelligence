# Licensing and attribution

I use the root Apache-2.0 license for the original application code in this repository. That license does not grant rights to the Qwen base model, my LoRA adapter, or any collected dataset.

The [Hugging Face adapter repository](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q) reports the license metadata value `other`. I do not interpret that value as a separate Apache, MIT, or other license grant. I review the model card and repository terms before redistributing the adapter.

I reviewed ten quantum-data sources and kept their source-specific conditions in [my source register](../research/SOURCES_AND_LICENSES.md). The important limits are:

- PQID terms vary by source repository and exact license. Its 66,693 prepared records remain `review_required`; they are not SFT-approved.
- I held out the prepared MQT Bench circuit examples because the software license does not settle terms for every generated circuit in the local corpus.
- I held out the prepared QASMBench examples because the available license and third-party source notices did not resolve the complete circuit-data scope.
- Other sources may require attribution, notices, citations, or third-party review even where a permissive license was identified.

I have not copied training rows, source archives, model checkpoints, or model caches into this application repository. The source register records what I checked; it is not a license grant or approval for a particular use. Before using data or adapter weights, I check the exact source terms and the intended use.

If you have evidence of a licensing or attribution concern involving material or a model distribution linked here, please [open an issue](https://github.com/Sri-Karthikeya/quantum-intelligence/issues) with the affected material, source URL, applicable license, and supporting evidence. I will investigate substantiated concerns and remove affected material or stop/remove affected model distributions when necessary. Removing material does not undo prior use or resolve any rights violation that may already have occurred.
