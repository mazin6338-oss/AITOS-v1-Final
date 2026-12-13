---
Architecture Version: 2.0
Release: Canonical v2
Status: Approved
Last Updated: 2026-12-13
---

# AITOS v2 Module Index

| Order | Module ID | Module Name | Version | Status | Dependencies | Input Modules | Output Modules | Evidence Level |
|---|---|---|---|---|---|---|---|---|
| 1 | AITOS-MICRO-08 | Market Microstructure Engine | 1.0 | Spec Drafted | AITOS-MD-01..07 | AITOS-DATA (market data) | AITOS-MSTRUCT-11, AITOS-EXOTC-09, AITOS-SESSION-10, AITOS-ALPHA, AITOS-CONTEXT, AITOS-EXEC-14, AITOS-MONITOR | E1 |
| 2 | AITOS-EXOTC-09 | Exchange & OTC Venue Management | 1.0 | Spec Drafted | AITOS-MICRO-08, AITOS-EFF-07, AITOS-RISK (credit) | AITOS-MICRO-08, AITOS-RISK-10, market data feeds | AITOS-SESSION-10, AITOS-EXEC-14, AITOS-MONITOR | E1 |
| 3 | AITOS-SESSION-10 | Trading Session & Market Calendar Engine | 1.0 | Spec Outline | AITOS-EXOTC-09, AITOS-MICRO-08, AITOS-EFF-07 | AITOS-EXOTC-09, AITOS-MICRO-08, calendars, time source | AITOS-MSTRUCT-11, AITOS-EXEC-14, AITOS-ALPHA, AITOS-CONTEXT, AITOS-MONITOR | E0 |
| 4 | AITOS-MEF-07 | Market Efficiency Evaluation & Strategy Validation | 4.0 | Spec Outline | AITOS-MD-01..06 | AITOS-REGIME, AITOS-RISK, AITOS-EXEC, AITOS-PORT, AITOS-ALPHA, AITOS-MONITOR | AITOS-ALPHA (signal validation), AITOS-CONTEXT | E0 |
| 5 | AITOS-MSTRUCT-11 | Market Structure Engine | 2.0 | Implemented | AITOS-MICRO-08, AITOS-SESSION-10, AITOS-RISK-10 | AITOS-MICRO-08, AITOS-SESSION-10, AITOS-RISK-10 | AITOS-ALPHA, AITOS-CTA-12, AITOS-WYCKOFF-13, AITOS-CONTEXT, AITOS-MONITOR | E3 |
| 6 | AITOS-CTA-12 | Classical Technical Analysis Engine | 1.0 | Spec Drafted | AITOS-MICRO-08, AITOS-MSTRUCT-11, AITOS-SESSION-10, AITOS-RISK-10 | AITOS-MSTRUCT-11, AITOS-SESSION-10 | AITOS-ALPHA, AITOS-WYCKOFF-13, AITOS-CONTEXT, AITOS-MONITOR | E1 |
| 7 | AITOS-WYCKOFF-13 | Wyckoff Method Engine | 1.1 | Spec Drafted | AITOS-MSTRUCT-11, AITOS-CTA-12, AITOS-MICRO-08, AITOS-SESSION-10, AITOS-RISK-10 | AITOS-MSTRUCT-11, AITOS-CTA-12, AITOS-MICRO-EXT (future), AITOS-SESSION-10 | AITOS-ALPHA, AITOS-SMC, AITOS-CONTEXT, AITOS-MONITOR | E1 |
| 8 | AITOS-SMC | Smart Money Concepts Engine | 1.0 | Spec Outline | AITOS-MICRO-08, AITOS-MSTRUCT-11, AITOS-CTA-12, AITOS-WYCKOFF-13, AITOS-SESSION-10, AITOS-MEF-07 | AITOS-MICRO-08, AITOS-MSTRUCT-11, AITOS-CTA-12, AITOS-WYCKOFF-13, AITOS-SESSION-10, AITOS-MEF-07 | AITOS-CONTEXT, AITOS-ALPHA | E0 |
| 9 | AITOS-CONTEXT | Market Context Engine | 1.0 | Not Started | AITOS-MSTRUCT-11, AITOS-CTA-12, AITOS-WYCKOFF-13, AITOS-SMC, AITOS-MEF-07, AITOS-MICRO-08, AITOS-SESSION-10 | All analysis modules | AITOS-ALPHA, AITOS-RISK-10, AITOS-PORT, AITOS-AI, AITOS-MONITOR | E0 |
| 10 | AITOS-ALPHA | Alpha Decision Engine | 1.0 | Not Started | AITOS-CONTEXT | AITOS-CONTEXT | AITOS-RISK-10, AITOS-PORT | E0 |
| 11 | AITOS-RISK | Risk Management Engine | 1.0 | Not Started | AITOS-CONTEXT, AITOS-PORT (as service) | AITOS-CONTEXT, AITOS-PORT (state) | AITOS-PORT (risk constraints), AITOS-MONITOR | E0 |
| 12 | AITOS-PORT | Portfolio Management Engine | 1.0 | Not Started | AITOS-ALPHA, AITOS-RISK, AITOS-CONTEXT | AITOS-ALPHA, AITOS-RISK, AITOS-CONTEXT | AITOS-EXEC-14, AITOS-MONITOR | E0 |
| 13 | AITOS-EXEC | Execution Engine | 1.0 | Not Started | AITOS-MICRO-08, AITOS-EXOTC-09, AITOS-SESSION-10, AITOS-PORT | AITOS-MICRO-08, AITOS-EXOTC-09, AITOS-SESSION-10, AITOS-PORT | AITOS-MONITOR | E0 |
| 14 | AITOS-MONITOR | Monitoring & Health Engine | 1.0 | Not Started | All modules | All modules | AITOS-LEARN, AITOS-AI, alerts | E0 |
| 15 | AITOS-LEARN | Learning Engine | 1.0 | Not Started | AITOS-MONITOR, all trainable modules | AITOS-MONITOR, all trainable modules | Updated model parameters to respective modules | E0 |
| 16 | AITOS-AI | AI Decision & Reasoning Engine | 1.0 | Not Started | AITOS-CONTEXT, AITOS-ALPHA, AITOS-RISK, AITOS-PORT, AITOS-MONITOR | AITOS-CONTEXT, AITOS-ALPHA, AITOS-RISK, AITOS-PORT, AITOS-MONITOR | AITOS-EXEC-14 (override), AITOS-PORT (override) | E0 |
| 17 | AITOS-DEV-AGENT | AITOS Development Agent | 1.0 | Proposed | All modules | User commands, GitHub Events | Repository updates, PRs, Docs | E0 |

Status and Evidence Level follow `PROJECT_STATUS.md` and `EVIDENCE_MODEL.md`.
