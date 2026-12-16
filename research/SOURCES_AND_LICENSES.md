# Source terms summary

This summary follows the parent workspace's current `training_data/LICENCES_AND_SOURCES.md`. It records preparation status for the downloaded material; it is not a blanket approval for a training run, model-weight publication, or redistribution.

| Collection | Local audit status | Key handling note |
|---|---|---|
| Kaggle Quantum execution data | CC0 identified for the downloaded export | [Project Kaggle dataset page](https://www.kaggle.com/datasets/pallasrikarthikeya/adaption-quantum-mutation-diagnosis-quantum-prompt?select=kaggle-dataset-cover.png). Competition rules remain separate; 800 training rows and 200 held-out test rows were reported in the source register. |
| Quantum circuit-learning replication data, DOI 10.57903/UJ/KUPS20 | CC0 identified | Retain scholarly citation and source archive provenance. |
| PQID | Mixed, row-specific terms | Preserve each exact repository license, attribution, and source URL. The parent workspace's 66,693-row upload is a quality-improvement candidate, not SFT-approved. |
| QCV-Dataset | MIT identified | Preserve its citation and license notices. |
| MQT Bench generated corpus | Unresolved for the local generated circuit corpus | MIT for the generator does not establish terms for all 75,709 local QASM files. Hold pending clarification. |
| QASMBench | Unresolved for circuit-data scope | Local Battelle license scope and third-party circuit sources require review; do not label all circuit data BSD. |
| Qiskit Tutorials | Apache-2.0 snapshot, with third-party checks | Preserve notices, identify archived snapshot, inspect third-party material. |
| PennyLane demos | Apache-2.0 demos; one utility has a separate BSD-3-Clause exception | Preserve that component exception when relevant. |
| Cirq | Apache-2.0 with component notices | Preserve root/component notices and identify the local version evidence. |
| Microsoft QuantumKatas | MIT with NOTICE requirements | Keep the NOTICE and any component-specific conditions with selected material. |

Keep source terms separate from the adapter repository's license metadata. The adapter currently reports `other`; this application does not infer a separate license grant. See [licensing notes](../docs/LICENSING.md) and the detailed original-workspace register.
