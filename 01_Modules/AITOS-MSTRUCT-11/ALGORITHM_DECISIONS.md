---
Module: AITOS-MSTRUCT-11
Version: 1.0.0
Status: Approved
Date: 2026-08-08
---

# MSTRUCT-11: Algorithmic Decisions & Engineering Resolution

## 1. Executive Summary
This document records the final engineering decisions made during Step 03 (Algorithm Specification) to resolve research ambiguities and establish a deterministic implementation baseline.

## 2. Decision Matrix

| Component | Decision | Justification |
|---|---|---|
| **Swing Detection** | Fixed $N=3$ | Guarantees determinism; prevents unstable adaptive windows. |
| **Confirmation Delay** | $N$ bars | Eliminates look-ahead bias and repainting. |
| **BOS Confirmation** | Candle Close | Reduces noise compared to wick-only breaches. |
| **Price Equality** | $1.0 \times TickSize$ | Aligns with instrument precision; bans magic number fallbacks. |
| **HMM Update** | Offline Calibration Only | Prevents online probability drift and feedback loops. |
| **ML Models** | SUSPENDED | Pending formal target definitions and labeled datasets. |
| **Warm-up** | 100 Bars | Derived lower bound for indicator and filter stability. |

## 3. Conflict Resolution: BOS vs CHoCH
**Decision:** **CHoCH overrides BOS.**
**Rationale:** A Change of Character represents a fundamental shift in the structural leg origin, which occupies a higher hierarchical level than a simple Break of Structure (trend continuation). If both conditions are met, the reversal (CHoCH) is the authoritative state transition.

## 4. Feature f6 Encoding
**Decision:** **Signed Categorical Encoding.**
*   $+1$: Bullish BOS
*   $-1$: Bearish BOS
*   $+2$: Bullish CHoCH
*   $-2$: Bearish CHoCH
*   $0$: No Structural Event
**Rationale:** Provides a clear, non-ambiguous input for the HMM emission model to distinguish between continuation and reversal events.

## 5. Metadata Dependency
**Decision:** **Strict Precision Contract.**
The engine will not "guess" decimal places for Forex or other assets. It requires the `TickSize` metadata from the input stream. Failure to provide this results in an `UNRECOVERABLE_CONFIG_ERROR`.

## 6. A1 Correction: Trend Initiation, BOS Uniqueness, HMM Stability (2026-12-19)

**Problem.** Step 03 §§8–10 did not define how the structural state leaves its initial RANGE. The Step 04 engine starts with `active_trend = 0`; BOS never changed it, and CHoCH requires UPTREND or DOWNTREND. As a result the trend never left RANGE, CHoCH was unreachable, and `StrategyBias` was constant (`allow_long = allow_short = prefer_mean_reversion = true`). In addition, BOS fired on every bar that closed beyond the last swing (30 alerts in a 30-bar rally), and the HMM correction underflowed to a uniform belief when features were far from all emission means, which `argmax` then reported as `UPTREND`.

| Component | Decision | Justification |
|---|---|---|
| **Trend initiation** | The first BOS in RANGE sets the trend (Bullish BOS → UPTREND, Bearish BOS → DOWNTREND). | A break of structure out of a range is the standard definition of a new trend; it makes CHoCH reachable without adding new parameters. Approved by the project owner. |
| **BOS uniqueness** | Each confirmed swing can be broken at most once. | A break is an event, not a state; repeated alerts would inflate f6 and downstream signal counts. |
| **Trend change reset** | On any trend change, $SH_{max}$ / $SL_{min}$ and the key swing restart from the transition bar. | Prevents a stale extreme from a prior trend selecting the wrong key swing for CHoCH. |
| **HMM numerics** | Log-space correction with max-subtraction before the existing $1e-10$ floor. | Mathematically identical posterior when no underflow occurs; correct posterior when it would. |

**Affected:** `ALGORITHM_SPECIFICATION.md` §§8–10, §13; `implementation/engine.py`; `tests/test_engine.py`. **Interfaces:** unchanged. **Migration:** none; outputs change only where the previous behavior was defective. **Validation:** regression tests for each decision in `tests/test_engine.py`.

---
*Authorized by: Chief Systems Architect*
