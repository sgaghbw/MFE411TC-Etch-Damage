# Data folder - access and governance

## Why the data is not in this repository

The Etch dataset is released under the MFE411TC scenario-pack conditions. Those
conditions state, among other things, that the data:

* may be used only for this module's assessment;
* must not be redistributed or uploaded to public repositories;
* must not be shared through direct links to the source folder;
* must not be sent to unapproved external services.

A public GitHub repository is a redistribution channel, so committing
`Etch.csv` would breach those conditions. The file is therefore excluded by
`.gitignore` and every script fails with an explicit message when it is absent.

## How to obtain the data

1. Sign in to the university Box space with your XJTLU account.
2. Open the scenario catalogue issued by the Module Leader.
3. Download the folder `Case_3_Production_Etch`.
4. Place the files as follows:

```
data/raw/Etch.csv                      <- required
data/raw/scenario_instruction.docx     <- optional, the task statement
```

The expected schema is 2358 rows and 93 columns: one outcome column `Y`, ninety
numeric process columns, and two identifier columns (`EQP_ID`, `Chamber ID`).

## What is committed

`data/processed/` is also ignored, because it can be regenerated in seconds by
`scripts/02_engineer_features.py`. Anything derived from the raw file inherits
the same confidentiality constraints as the raw file itself.

The repository therefore contains code, configuration and the aggregated
result tables in `outputs/tables/`, which report only group-level statistics and
contain no record-level equipment data.

## Provenance

| Field | Value |
|---|---|
| Source | MFE411TC scenario pack, Case 3 (Production_Etch) |
| Domain | Semiconductor / panel dry-etch process, E-SD-Damage defect |
| Access | Restricted, module assessment only |
| Records | 2358 process runs |
| Columns | 93 (1 outcome, 90 process variables, 2 identifiers) |
