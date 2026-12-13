---
Architecture Version: 2.0
Release: Canonical v2
Status: Approved
Last Updated: 2026-12-13
---

# Project Roadmap: AITOS v2 Development Sprints

## Table of Contents
1.  [Introduction](#1-introduction)
2.  [Sprint Overview](#2-sprint-overview)
3.  [Sprint Details](#3-sprint-details)
    *   [Sprint 0: Governance Foundation (GF-001)](#sprint-0-governance-foundation-gf-001)
    *   [Sprint 1: Market Foundations](#sprint-1-market-foundations)
    *   [Sprint 2: Decision Layer](#sprint-2-decision-layer)
    *   [Sprint 3: Risk Layer](#sprint-3-risk-layer)
    *   [Sprint 4: Portfolio Layer](#sprint-4-portfolio-layer)
    *   [Sprint 5: Execution Layer](#sprint-5-execution-layer)
    *   [Sprint 6: Observability Layer](#sprint-6-observability-layer)
    *   [Sprint 7: Continuous Learning Layer](#sprint-7-continuous-learning-layer)
    *   [Sprint 8: AI Supervisory Layer](#sprint-8-ai-supervisory-layer)
    *   [Sprint 9: Self-Evolution Layer (AITOS Dev Agent)](#sprint-9-self-evolution-layer-aitos-dev-agent)
4.  [Conclusion](#4-conclusion)

## 1. Introduction
This document outlines the official development roadmap for the AITOS v2 project, structured into sequential Sprints. Each Sprint focuses on delivering a set of functionalities, building upon the foundational layers of the system. The roadmap is a living document and will be updated as the project progresses.

This is the single canonical roadmap. It replaces the former root `ROADMAP.md` and `00_Architecture/DEVELOPMENT_ROADMAP.md`. Sprints follow strict dependency order so that each layer can be built and tested without stubs for downstream modules. Per-module status lives in [`PROJECT_STATUS.md`](../PROJECT_STATUS.md).

### Module Delivery Phases
Every module in every Sprint passes through the same phases. A Sprint is complete only when all its modules reach the phase the Sprint targets. Each phase maps to an evidence level in [`EVIDENCE_MODEL.md`](EVIDENCE_MODEL.md).

| Phase | Work | Evidence Level reached |
|---|---|---|
| 1. Architecture Design | Place the module in the system architecture, data flows and dependencies. | E0 → E1 |
| 2. Module Specification | Functional and non-functional requirements, interfaces (`INTERFACE.md`, `06_Interfaces`), data structures, algorithms. | E1 → E2 |
| 3. Python Implementation | Source code following `07_Standards/Coding_Standards.md`, with unit tests. | E3 |
| 4. Integration | Connect to upstream and downstream modules; unit and integration tests pass reproducibly. | E4 |
| 5. Backtesting | Historical tests: profitability, risk, max drawdown, robustness, overfitting checks. | E5 |
| 6. Paper Trading | Run on live data in simulation; validate stability and error handling. | E6 |
| 7. Live Trading | Deploy with real capital under continuous monitoring. | E7 |

## 2. Sprint Overview

| Sprint | Goal | Status | Progress |
|---|---|---|---|
| Sprint 0 | Establish Governance Foundation | Implemented | 100% |
| Sprint 0.1 | Interface & Standards Foundation | Implemented | 100% |
| Sprint 0.2 | Enhanced Traceability & AI Governance | Implemented | 100% |
| Sprint 0.3 | Architecture Fitness Validation & Freeze | Implemented | 100% |
| Sprint 1 | Build Market Analysis Capabilities | In Progress | 1/8 modules implemented (E3), 0/8 tested (E4) |
| Sprint 2 | Create Context & Alpha Engines | Planned | 0% |
| Sprint 3 | Build Risk Evaluation & Constraints | Planned | 0% |
| Sprint 4 | Construct Optimal Portfolios | Planned | 0% |
| Sprint 5 | Implement Smart Order Routing & Execution | Planned | 0% |
| Sprint 6 | Provide System-wide Monitoring & Alerts | Planned | 0% |
| Sprint 7 | Enable Online & Batch Learning Pipelines | Planned | 0% |
| Sprint 8 | Integrate High-level AI Decision Maker | Planned | 0% |
| Sprint 9 | Build Development Agent | Planned | 0% |

## 3. Sprint Details

### Sprint 0: Governance Foundation (GF-001)
**Goal:** Establish the foundational governance documents for the AITOS v2 project.
**Status:** Implemented
**Progress:** 100%
**Key Deliverables:** `PROJECT_PRINCIPLES.md`, `DEVELOPMENT_WORKFLOW.md`, `QUALITY_GATE.md`, `EVIDENCE_MODEL.md`, `TRACEABILITY.md`.

### Sprint 0.1: Interface & Standards Foundation
**Goal:** Formalize all module interfaces and engineering standards.
**Status:** Implemented
**Progress:** 100%
**Key Deliverables:** `06_Interfaces/*.schema`, `07_Standards/*.md`.

### Sprint 0.2: Enhanced Traceability & AI Governance
**Goal:** Implement machine-readable traceability and expand AI governance principles.
**Status:** Implemented
**Progress:** 100%
**Key Deliverables:** Updated `TRACEABILITY.md`, updated `AI_ARCHITECTURE.md`.

### Sprint 0.3: Architecture Fitness Validation & Freeze
**Goal:** Develop mechanisms to ensure continuous architectural adherence and declare Architecture Freeze.
**Status:** Implemented
**Progress:** 100%
**Key Deliverables:** `ARCHITECTURE_FITNESS_VALIDATION.md`.

### Sprint 1: Market Foundations
**Goal:** Build all market analysis capabilities necessary to produce a unified market context.
**Status:** In Progress
**Progress:** Implemented: 1/8 (MSTRUCT-11, E3). Specs drafted: 4/8 (E1). Spec outline only: 3/8 (E0). Tested to E4: 0/8.
**Next:** MSTRUCT-11 Step 06, CI test runs and integration tests (E4); algorithm specifications for the four drafted modules (E2); full specifications for MEF-07, SESSION-10 and SMC.
**Modules:** AITOS-MICRO-08, AITOS-EXOTC-09, AITOS-SESSION-10, AITOS-MEF-07, AITOS-MSTRUCT-11, AITOS-CTA-12, AITOS-WYCKOFF-13, AITOS-SMC.

### Sprint 2: Decision Layer
**Goal:** Create the Context Engine that normalizes all analysis, and the Alpha Engine that generates initial trading signals.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-CONTEXT, AITOS-ALPHA.

### Sprint 3: Risk Layer
**Goal:** Build risk evaluation and constraint generation.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-RISK.

### Sprint 4: Portfolio Layer
**Goal:** Construct optimal portfolios under risk constraints.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-PORT.

### Sprint 5: Execution Layer
**Goal:** Implement smart order routing and execution.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-EXEC.

### Sprint 6: Observability Layer
**Goal:** Provide system‑wide monitoring, logging, and alerting.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-MONITOR.

### Sprint 7: Continuous Learning Layer
**Goal:** Enable online and batch learning pipelines that improve all trainable modules.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-LEARN.

### Sprint 8: AI Supervisory Layer
**Goal:** Integrate a high‑level AI decision maker that can override automated decisions based on holistic reasoning.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-AI.

### Sprint 9: Self-Evolution Layer (AITOS Dev Agent)
**Goal:** Build the development agent that manages the repository and documentation.
**Status:** Planned
**Progress:** 0%
**Modules:** AITOS-DEV-AGENT.

## 4. Conclusion
This roadmap provides a clear path for the iterative development of AITOS v2, ensuring that each phase is systematically built, tested, and integrated to achieve the project's overarching goals.
