# Dependency order

**Owner: Dhanush (sole owner).** This is Dhanush's own project, not a team project. He owns every layer (L1 to L13), every spec and all code. The project began as a five-person split; that split no longer applies, and the logs and artifacts now name Dhanush as the owner everywhere.

## 1. Dependencies

A layer cannot start until the artifacts it is built from exist (worksheet rule).

| Layer | Artifact | Built from | Qs | Owner |
|---|---|---|---|---|
| 1 | A1 Product Requirements | — | 22 | Dhanush |
| 2 | A2 Scope and Constraints | A1 | 23 | Dhanush |
| 3 | A3 Incident and Evidence Catalog | A1, A2 | 37 | Dhanush |
| 4 | A4 Requirements | A1, A2, A3 | 34 | Dhanush |
| 5 | A5 Threat Model | A3, A4 | 28 | Dhanush |
| 6 | A6 System Architecture | A4, A5 | 39 | Dhanush |
| 7 | A7 Data and Interface | A4, A6 | 64 | Dhanush |
| 8 | A8 Workflow | A6, A7 | 48 | Dhanush |
| 9 | A9 Agent Design | A3, A7, A8 | 53 | Dhanush |
| 10 | A10 Inference and Retrieval | A2, A9 | 64 | Dhanush |
| 11 | A11 Safe Remediation | A5, A8, A9 | 92 | Dhanush |
| 12 | A12 Reliability and Evaluation | A3, A4, A10, A11 | 83 | Dhanush |
| 13 | A13 Implementation Plan | A1–A12 | 58 | Dhanush |

```mermaid
graph LR
  A2 --> A3 --> A4 --> A5 --> A6 --> A7 --> A8 --> A9
  A9 --> A10
  A9 --> A11
  A10 --> A12
  A11 --> A12
  A12 --> A13
```

**The chain is almost fully sequential.** Only **A10 and A11** can be built at the same time (both need A9, neither needs the other). In a one-person project they run one after the other, or in parallel agent sessions.
