# Roadmap

| Stage | Deliverable | Acceptance criterion |
| --- | --- | --- |
| Initial release | Command-line comparison for inflation, policy rates, GDP and unemployment | The documented commands return period-aligned data for both regions, both exports include provenance, and offline tests pass. |
| After release | Detect upstream series or schema changes | A manually triggered integration job requests a short historical window and checks the identity, units and presence of observations for all series. |
| Next research milestone | Improve reproducibility across data revisions | A user can save a dated snapshot and compare it with a later retrieval, including values that became missing or were revised. |
| Candidate extension | Quarterly real GDP growth | Document an official, comparable series for each region and test seasonal adjustment and quarter alignment before adding it to the catalog. |

Priorities can change with reproducible issues and research use cases reported by contributors.
