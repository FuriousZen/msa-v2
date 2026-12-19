# Release review

**Decision: local research use only.** The strongest validation model failed the later-period test. It must not supply operational schedules. No public deployment was attempted.

Six context-isolated reviewers examined the rebuild. This report summarizes their findings, changes and residual risks.

| Reviewer | Finding and resolution |
| --- | --- |
| ML science | Independently reproduced all 700 predictions, pooled forest validation R², test metrics and the cheaper lookup. The stated negative result stands. No outcome-leakage finding. Full-extract company discovery revealed category availability, so the next evaluation needs a vocabulary fixed in advance. |
| Data engineering | Rebuilt the minimized fixture and verified SHA-256, exclusions and retained rows. Permit identifiers depend on export order. Import now refuses a different snapshot in a populated database. The synthetic test runs wholly in memory. |
| Software | The non-root container could not overwrite the original report. Changed file ownership and tested actual fresh training. Fixed the hardcoded tuning database and checked the test database URI. Serialized edits, blocked inactive duplicate entry and handled missing rows. |
| Operations | Verified Compose wiring by inspection. Added PGDATABASE propagation to every application process and timestamped backup instructions that use the selected database. Restore was exercised against a separate PostgreSQL database. |
| Interview | Confirmed one-page layout, six discussion prompts and arithmetic. Clarified the distinction between the semester project and rebuild. Replaced claims about physical installations with permit counts. |
| Product QA | Added property type, valuation and row identifiers where relevant. Removed refitting before initial training, aligned minimum cost and required a full year of follow-up on manual entries. Staff should still check real-world duplicates and representative sampling. |

## Checks performed

- Local and Docker regression tests exercise actual PostgreSQL migrations, snapshot identity, temporal separation, masked outcomes, ML score recomputation, scoped history, edit/refit, duplicate handling, rollback, API validation and explanations.
- A clean second PostgreSQL database ran migrations, import and a full 400-trial study under the unprivileged container user. Forest validation R² 0.1313296, holdout R² −0.0601228 and MAE 51.1967 reproduced. The best XGBoost score shifted from 0.12691 on the host to 0.12625 in Linux. Platform and adaptive search differences can change results. The ranking held.
- A custom-format database backup restored 3,500 projects, 800 trials, 815 finished tracking runs and one version. The test suite exercises model rollback and rejects an invalid ID without deactivating the working release.
- Browser checks covered sign-in, estimation, history, project list, narrow-screen layout and all five analytics views. API load results are in reports/latency.json.
- The one-page PDF was rendered, inspected and page-count checked. The editable source is docs/brief.html.

## Open limits

The holdout is mostly Minneapolis. Public data can be revised. Applicability to the original client has not been established. The workbook was not included. Installation and administrative closure can be different dates. No basis exists to claim the originally described 2025 scores, a production deployment, or generalization from synthetic records. See operations.md for the local-only trust boundary.
