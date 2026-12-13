# AITOS Project Status (PROJECT_STATUS)

This document tracks the **actual** progress of every AITOS v2 module, measured with the evidence levels defined in [EVIDENCE_MODEL.md](00_Architecture/EVIDENCE_MODEL.md). A module's status is raised only when the evidence for the next level exists in this repository.

Last reviewed: 2026-12-13

## Status Definitions

| Status | Meaning |
|---|---|
| Not Started | No specification file for the module. |
| Spec Outline | The specification lists section headings only, with no content. |
| Spec Drafted | Detailed specification (models, rules, pseudocode) exists but has not been reviewed or formalized into an algorithm specification. |
| Implemented | Code exists for the module (E3). |
| Tested | Unit and integration tests pass and are reproducible (E4). |
| Production | Evidence level E7 reached. |

## Module Status

| Module ID | Module Name | Status | Evidence Level | Notes |
|---|---|---|---|---|
| AITOS-MSTRUCT-11 | Market Structure Engine | Implemented | E3 | `ALGORITHM_SPECIFICATION.md`, `implementation/engine.py`, 16 unit tests in `tests/test_engine.py`. Tests are reported passing locally (`docs/TASKS_LOG.md`) but no CI runs them and there are no integration tests yet, so E4 is not reached. Step 06 not started. |
| AITOS-MICRO-08 | Market Microstructure Engine | Spec Drafted | E1 | Detailed `SPECIFICATION.md`. No code or tests. |
| AITOS-EXOTC-09 | Exchange & OTC Venue Management | Spec Drafted | E1 | Detailed `SPECIFICATION.md`. No code or tests. |
| AITOS-CTA-12 | Classical Technical Analysis Engine | Spec Drafted | E1 | Detailed `SPECIFICATION.md`. No code or tests. |
| AITOS-WYCKOFF-13 | Wyckoff Method Engine | Spec Drafted | E1 | Detailed `SPECIFICATION.md`. No code or tests. |
| AITOS-MEF-07 | Market Efficiency Evaluation | Spec Outline | E0 | `SPECIFICATION.md` contains section headings only. |
| AITOS-SESSION-10 | Trading Session & Market Calendar Engine | Spec Outline | E0 | `SPECIFICATION.md` contains section headings only. |
| AITOS-SMC | Smart Money Concepts Engine | Spec Outline | E0 | `SPECIFICATION.md` is empty apart from its header. One non-empty research file (`03_Research/SMC/BOS/Definition.md`). |
| AITOS-CONTEXT | Market Context Engine | Not Started | E0 | Interface schema exists (`06_Interfaces/Context.schema`). |
| AITOS-ALPHA | Alpha Decision Engine | Not Started | E0 | Interface schema exists (`06_Interfaces/Signal.schema`). |
| AITOS-RISK | Risk Management Engine | Not Started | E0 | Interface schema exists (`06_Interfaces/Risk.schema`). |
| AITOS-PORT | Portfolio Management Engine | Not Started | E0 | Interface schema exists (`06_Interfaces/Portfolio.schema`). |
| AITOS-EXEC | Execution Engine | Not Started | E0 | Interface schema exists (`06_Interfaces/Execution.schema`). |
| AITOS-MONITOR | Monitoring & Health Engine | Not Started | E0 | — |
| AITOS-LEARN | Learning Engine | Not Started | E0 | — |
| AITOS-AI | AI Decision & Reasoning Engine | Not Started | E0 | — |
| AITOS-DEV-AGENT | AITOS Development Agent | Proposed | E0 | Proposal in `AITOS_Dev_Agent_Proposal.md`; untested GitHub client prototype in `05_Implementation/agent/`. |

Each module's own `README.md` carries a maturity table; for the seven non-implemented market modules it reads "Production Readiness: Not Ready", consistent with this file.

## Current Milestone

Architecture Freeze (v2.0) is declared, interfaces (`06_Interfaces`) and standards (`07_Standards`) are written, and the project is in **Sprint 1 — Market Foundations**.

- **Active work:** AITOS-MSTRUCT-11, the first module with code. Next: Step 06, reproducible test runs in CI, and integration tests to reach E4.
- **Other Sprint 1 modules:** five have drafted specifications (E1) that need review and an algorithm specification to reach E2; MEF-07, SESSION-10 and SMC need their specifications written.
- **Known gaps:** in every module, `ALGORITHMS.md`, `INTERFACE.md`, `TEST_PLAN.md`, `STATE_MACHINE.md` and `CHANGELOG.md` are empty placeholders. The seven `SPECIFICATION.pdf` files are byte-identical copies of one file, not per-module specifications. There is no `.github/workflows`, so the Quality Gate is not enforced automatically.

The canonical roadmap is [00_Architecture/ROADMAP.md](00_Architecture/ROADMAP.md).
