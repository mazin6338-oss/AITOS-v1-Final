---
Module: AITOS-MSTRUCT-11
Module Name: Market Structure Engine
Version: 1.0.0
Status: STEP 05 FINAL — IMPLEMENTED AND VERIFIED
Step: 05 — Test Specification
Date: 2026-08-15
Authority: Authoritative repository sources listed in §3
Architecture Freeze: ACTIVE
Architectural Decision: APPROVED WITH DOCUMENTED EXTERNAL DEPENDENCIES
---

# AITOS-MSTRUCT-11: Test Specification

## Table of Contents

1. [Purpose](#1-purpose)
2. [Scope and Non-Scope](#2-scope-and-non-scope)
3. [Authoritative Sources and Precedence](#3-authoritative-sources-and-precedence)
4. [Test Design Principles](#4-test-design-principles)
5. [Test Execution Layers and Evidence Artifacts](#5-test-execution-layers-and-evidence-artifacts)
6. [Test Catalog](#6-test-catalog)
7. [Interface Contract Coverage](#7-interface-contract-coverage)
8. [HMM Parameter Contract Coverage](#8-hmm-parameter-contract-coverage)
9. [No-Look-Ahead and Temporal Isolation Coverage](#9-no-look-ahead-and-temporal-isolation-coverage)
10. [Determinism and Replay Coverage](#10-determinism-and-replay-coverage)
11. [Performance and Historical Evidence Coverage](#11-performance-and-historical-evidence-coverage)
12. [Traceability Matrix](#12-traceability-matrix)
13. [Architect Review Resolutions](#13-architect-review-resolutions)
14. [Open Requirements and Specification Gaps](#14-open-requirements-and-specification-gaps)
15. [Step 05 Architect Review Resolution](#15-step-05-architect-review-resolution)
16. [Step 05 Exit Criteria](#16-step-05-exit-criteria)

## 1. Purpose

This specification defines the test requirements for **AITOS-MSTRUCT-11**, the Market Structure Engine. It translates the approved algorithm, contracts, deterministic behavior, error handling, and evidence expectations into stable, traceable test IDs before any Step 06 test implementation begins.

The document is a specification, not an implementation plan. A listed test does not authorize a change to `engine.py`, contract schemas, or the approved Step 03 algorithm. Where the repository does not define a requirement precisely enough to test, the item is recorded in §13 rather than inferred.

## 2. Scope and Non-Scope

The scope covers deterministic processing of closed OHLCV bars, swing and structural-event detection, feature extraction, HMM parameter validation and forward filtering, contract outputs, temporal isolation, error behavior, replay, and the evidence obligations that are explicitly present in the repository.

This specification does not define new HMM calibration values, datasets, labels, benchmark hardware, output adapters, online learning behavior, or unapproved thresholds. It does not implement tests, modify Step 04, or begin Step 06.

## 3. Authoritative Sources and Precedence

The source hierarchy follows the task authority rule. Where sources conflict, the conflict is recorded in §13 and no silent resolution is made.

| Priority | Source | Relevant authority |
|---|---|---|
| 1 | `SPECIFICATION.md` | Approved module purpose, dependencies, validation/evidence targets, performance statements, and legacy scope. |
| 2 | `IMPLEMENTATION_READINESS.md` | Step 01 readiness, dependency assertions, data-gap reset requirement, and evidence-readiness statement. |
| 3 | `CONTRACT_VALIDATION.md` and `06_Interfaces/*.schema` | Step 02 I01–I06 compatibility claims and canonical machine-readable contract fields. |
| 4 | `ALGORITHM_SPECIFICATION.md` and `ALGORITHM_DECISIONS.md` | Approved deterministic Step 03 processing, algorithms, precedence, warm-up, no-look-ahead, and runtime HMM rules. |
| 5 | `HMM_PARAMETER_CONTRACT.md` | Runtime HMM parameter format and validation requirements. |
| 6 | `implementation/engine.py` and `tests/test_engine.py` | Step 04 behavior and existing test evidence only; these files do not establish new requirements. |

## 4. Test Design Principles

Every test is deterministic, isolated, and traceable to a repository source. Test fixtures must use closed-bar data only, must control all timestamps explicitly, and must not use future bars to determine current expectations. Tests requiring calibrated HMM inputs must use externally approved fixture parameters; this specification does not authorize synthetic calibration or runtime training.

Test IDs are stable and sequential. The catalog contains **72 test IDs**, derived from the authoritative coverage reviewed for this Step 05 creation; no target count was imposed. A test marked **Blocked** remains a specified requirement but cannot receive a pass/fail implementation result until its listed dependency or architect decision is resolved.

## 5. Test Execution Layers and Evidence Artifacts

| Layer | Purpose | Evidence artifact |
|---|---|---|
| Unit | Verify one deterministic function or state transition. | Test result, fixed input fixture, expected output assertion. |
| Contract | Validate accepted and rejected payloads against a canonical schema. | Schema validation result and payload fixture. |
| Integration | Verify contract mapping and module-boundary behavior. | Input/output mapping report and contract validation result. |
| Replay | Prove identical closed-bar sequences produce identical output and serialized state. | Two-run output comparison and state snapshot. |
| Performance | Measure an approved benchmark; apply an acceptance threshold only when current approved sources define one. | Reproducible benchmark report with environment metadata. |
| Historical / OOS | Evaluate an explicitly defined metric on an approved labelled dataset. | Dataset lineage, label protocol, metric report, and review record. |

## 6. Test Catalog

### 6.1 Input Validation, Error Handling, and Indicators

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T001 | Accept a schema-valid closed OHLCV bar. | Canonical OHLCV fixture. | A bar containing all required fields and an allowed timeframe. | The fixture validates against `OHLCVBar.schema`; fail if any required field or type is rejected. | `OHLCVBar.schema` §§7–41; Step 03 §3. |
| MSTRUCT-T002 | Reject a bar with a missing required OHLCV field. | One valid fixture. | Remove each required field one at a time. | Each malformed payload fails schema validation; fail if any is accepted. | `OHLCVBar.schema` §7. |
| MSTRUCT-T003 | Enforce timestamp, volume, and timeframe constraints. | Invalid field fixtures. | Invalid date-time, negative volume, and unsupported timeframe. | Each payload fails schema validation; fail if any is accepted. | `OHLCVBar.schema` §§9–38. |
| MSTRUCT-T004 | Handle invalid OHLCV values safely. | Engine initialized with positive TickSize. | A bar with `high < low`, and separate NaN-containing fixtures. | Return `Invalid OHLCV` with one-hot `INDETERMINATE` output and preserve accepted state; fail if invalid data is incorporated. | Step 03 §5; Step 04 `_is_valid_ohlcv`. |
| MSTRUCT-T005 | Apply the zero-range denominator guard. | Engine initialized with positive TickSize. | A bar where `high == low`. | Indicator processing completes without division failure and uses TickSize protection; fail on exception or non-finite derived values. | Step 03 §5. |
| MSTRUCT-T006 | Reject out-of-order input. | One accepted bar at time `t-1`. | A bar with `Timestamp_t < Timestamp_t-1`. | Return a deterministic `Chronological error` output and preserve prior state; fail if the bar is incorporated. | Step 03 §5; Step 04 `process_bar`. |
| MSTRUCT-T007 | Replace the latest duplicate-timestamp bar deterministically. | Accepted closed-bar history through `t-1`. | A replacement bar with `Timestamp_t == Timestamp_t-1`. | Rebuild the deterministic runtime state from the accepted history with the replacement as the final bar; output and serialized state equal a fresh replay of that replacement history. | Step 03 §5; Step 04 `process_bar`; architect resolution AR-001. |
| MSTRUCT-T008 | Require valid TickSize metadata. | Constructor fixture. | Missing, zero, and negative TickSize values. | Configuration error is raised; fail if precision is guessed or processing starts. | Step 03 §3 and §5; Algorithm Decisions §5. |
| MSTRUCT-T009 | Compute ATR(14) internally using Wilder smoothing. | At least 15 controlled bars. | A deterministic true-range sequence. | First ATR is the 14-bar average and subsequent ATR follows Wilder recurrence; fail on another period or recurrence. | Step 03 §6; Step 04 `_update_indicators`. |
| MSTRUCT-T010 | Compute ADX(14) from the stated directional-movement path. | Controlled trending and reversal sequences. | Bars that produce finite positive/negative directional movement. | ADX becomes finite only after required inputs are available and changes with the sequence; fail on non-finite or static invalid result. | Step 03 §6; Step 04 evidence. |
| MSTRUCT-T011 | Compute the 20-period volume SMA. | Twenty controlled volume observations. | Rolling volume sequence with known SMA. | `volume_sma` equals the latest 20 closed-bar volumes divided by 20 and updates only after a new closed bar; fail if absent or inconsistent. | Step 03 §4 and §6; Step 04 `_update_indicators`. |
| MSTRUCT-T012 | Reset and re-warm after a data gap greater than 10 bars. **Blocked by implementation gap.** | A defined bar interval convention. | A sequence containing a gap exceeding 10 bars. | State resets and requires re-warm-up before output; fail if state continues. | Step 01 §3; OR-003. |

### 6.2 Swing Detection and Structural State

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T013 | Use fixed swing window `N = 3`. | Engine defaults. | A seven-bar candidate-swing sequence. | The candidate is assessed against exactly three bars on both sides; fail on a different window. | Step 03 §7; Algorithm Decisions §2. |
| MSTRUCT-T014 | Confirm swings only after three subsequent bars close. | Candidate high/low at index `i`. | Process bars through `i + 3`. | No swing is visible before close of `i + 3`; it is confirmed only at that point. | Step 03 §7 and §18. |
| MSTRUCT-T015 | Break equal-high ties in favor of the earlier index. | Equal-high sequence within an `N=3` window. | Two equal candidate highs. | Earlier index alone is the swing high; fail if later index wins or both are confirmed. | Step 03 §7. |
| MSTRUCT-T016 | Break equal-low ties in favor of the earlier index. | Equal-low sequence within an `N=3` window. | Two equal candidate lows. | Earlier index alone is the swing low; fail if later index wins or both are confirmed. | Step 03 §7. |
| MSTRUCT-T017 | Apply TickSize equality tolerance. | Known TickSize. | Prices differing by at most and then above one TickSize. | Equality classification follows `epsilon = TickSize × 1.0`; fail on undocumented tolerance. | Step 03 §7; Algorithm Decisions §2. |
| MSTRUCT-T018 | Update support and resistance from confirmed swings only. | Confirmed high and low fixtures. | A candidate swing followed by confirmation bars. | Levels do not change before confirmation and update to confirmed prices afterward. | Step 03 §§7–8. |
| MSTRUCT-T019 | Maintain the defined key structural leg. | Established uptrend and downtrend fixtures. | New extrema and associated confirmed swing origins. | `SL_key` / `SH_key` trace to the confirmed swing that initiated the current key leg; fail on another origin. | Step 03 §8. |

### 6.3 BOS, CHoCH, Liquidity Sweep, and Feature Extraction

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T020 | Apply the BOS buffer `delta = 0.2 × ATR(14)`. | Finite ATR and last confirmed swing. | Closes immediately below, at, and above the buffer boundary. | BOS fires only at the approved strict inequality; fail on an unbuffered or incorrect threshold. | Step 03 §9. |
| MSTRUCT-T021 | Detect bullish BOS in UPTREND or RANGE. | UPTREND and RANGE fixtures with `SH_last`. | Close above `SH_last + delta`. | Event encodes bullish BOS; fail for another event or no event. | Step 03 §9 and §12. |
| MSTRUCT-T022 | Detect bearish BOS in DOWNTREND or RANGE. | DOWNTREND and RANGE fixtures with `SL_last`. | Close below `SL_last - delta`. | Event encodes bearish BOS; fail for another event or no event. | Step 03 §9 and §12. |
| MSTRUCT-T023 | Detect bullish CHoCH from DOWNTREND. | DOWNTREND fixture with `SH_key`. | Close above `SH_key + delta`. | Event encodes bullish CHoCH and structural trend transition; fail otherwise. | Step 03 §10 and §12. |
| MSTRUCT-T024 | Detect bearish CHoCH from UPTREND. | UPTREND fixture with `SL_key`. | Close below `SL_key - delta`. | Event encodes bearish CHoCH and structural trend transition; fail otherwise. | Step 03 §10 and §12. |
| MSTRUCT-T025 | Give CHoCH precedence over BOS. | Fixture satisfying both conditions. | One closed bar that qualifies for both event types. | CHoCH is the single authoritative event; fail if BOS wins or both are emitted. | Algorithm Decisions §3. |
| MSTRUCT-T026 | Classify a liquidity sweep. **Blocked by implementation gap.** | Key swing and finite ATR. | `High_t > SH_key` with `Close_t <= SH_key + delta`. | Event is Liquidity Sweep rather than CHoCH; fail if classified as CHoCH or omitted after implementation. | Step 03 §11; OR-004. |
| MSTRUCT-T027 | Compute f1 as the 10-bar higher-high ratio. | At least 11 bars. | Controlled high sequence. | Result equals the count of consecutive higher highs divided by 10; fail on another window or denominator. | Step 03 §12. |
| MSTRUCT-T028 | Compute f2 as the 10-bar higher-low ratio. | At least 11 bars. | Controlled low sequence. | Result equals the count of consecutive higher lows divided by 10; fail on another window or denominator. | Step 03 §12. |
| MSTRUCT-T029 | Compute f3 from prior active levels only. | Distinct prior support and resistance. | A close whose result changes if current levels are used. | f3 uses levels from bar `t-1`; fail if current-bar levels affect it. | Step 03 §12 and §18. |
| MSTRUCT-T030 | Guard f3 when the active range denominator is zero. | Equal prior support and resistance. | Any closed bar. | f3 equals `0.5`; fail on division error or another fallback. | Step 03 §12. |
| MSTRUCT-T031 | Compute f4 as the z-scored log-price slope from five confirmed swings. | Five confirmed swing prices. | Controlled swing sequence and a separate zero-variance sequence. | f4 equals the least-squares slope of log prices divided by their standard deviation using exactly the latest five confirmed swings; f4 equals `0.0` if standard deviation is zero. Fail if unconfirmed swings, another count, or another normalization is used. | Step 03 §12; Step 04 `_extract_features`; architect resolution AR-004. |
| MSTRUCT-T032 | Normalize f5 as ADX(14) divided by 100. | Finite ADX. | Controlled ADX-producing sequence. | f5 equals ADX/100; fail on another normalization. | Step 03 §12. |
| MSTRUCT-T033 | Encode f6 with signed categorical structural-event values. | Event fixtures. | BOS_UP, BOS_DOWN, CHoCH_UP, CHoCH_DOWN, and no-event inputs. | Values are `+1`, `-1`, `+2`, `-2`, and `0` respectively; fail on other mapping. | Step 03 §12; Algorithm Decisions §4. |

### 6.4 HMM Parameter Contract and Forward Filtering

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T034 | Accept an externally supplied valid HMM parameter set. | Approved external calibration fixture. | 6×6 `A`, 6×6 means, and six 6×6 positive-definite covariance matrices. | Parameter contract validates and HMM becomes ready; fail if valid approved data is rejected. | HMM Contract §§1–3; Step 03 §§13–15. |
| MSTRUCT-T035 | Reject a transition matrix with dimensions other than 6×6. | Invalid matrix fixture. | Matrix with invalid shape. | HMM is not ready and inference does not start; fail if accepted. | HMM Contract §1. |
| MSTRUCT-T036 | Reject non-finite or negative transition probabilities. | Invalid matrix fixtures. | NaN, infinity, and negative entries. | HMM is not ready; fail if any invalid entry is accepted. | HMM Contract §1. |
| MSTRUCT-T037 | Enforce transition-row normalization. | Invalid matrix fixture. | A row whose sum is not `1.0 ± 1e-6`. | HMM is not ready; fail if accepted. | HMM Contract §1. |
| MSTRUCT-T038 | Enforce mean-matrix dimensions and finite values. | Invalid mean fixtures. | Wrong shape, NaN, and infinity. | HMM is not ready; fail if any invalid means are accepted. | HMM Contract §2. |
| MSTRUCT-T039 | Enforce covariance count, dimensions, and finite values. | Invalid covariance fixtures. | Wrong count, wrong shape, NaN, and infinity. | HMM is not ready; fail if any invalid covariance fixture is accepted. | HMM Contract §3. |
| MSTRUCT-T040 | Enforce positive-definite covariance matrices. | Singular and non-positive-definite fixtures. | Covariance determinant `<= 0`. | HMM is not ready; fail if invalid covariance is accepted. | HMM Contract §3. |
| MSTRUCT-T041 | Remain safely INDETERMINATE with missing parameters. | Engine with no HMM parameters. | Closed bars through and beyond warm-up. | No probabilistic inference occurs and belief remains INDETERMINATE; fail on fabricated parameters or another regime. | HMM Contract §4; Step 03 §15. |
| MSTRUCT-T042 | Remain safely INDETERMINATE with invalid parameters. | Invalid parameter fixture. | Closed bars through and beyond warm-up. | No probabilistic inference occurs and belief remains INDETERMINATE; fail on inference with invalid parameters. | HMM Contract §4. |
| MSTRUCT-T043 | Apply HMM prediction, correction, probability floor, and normalization. | Approved calibration fixture and feature vector. | One deterministic forward-filter step. | Posterior follows `A^T pi`, Gaussian correction, floor `1e-10`, and sums to one; fail on a different calculation. | Step 03 §13. |
| MSTRUCT-T044 | Keep HMM calibration frozen at runtime. | Approved calibration fixture. | Process repeated bar sequences and inspect parameter state. | `A`, means, and covariances remain unchanged; fail on online training or update. | Step 03 §§14–15; Algorithm Decisions §2. |

### 6.5 Warm-Up, No-Look-Ahead, Determinism, and State

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T045 | Enforce the approved 100-bar warm-up boundary. | Engine with valid external HMM parameters. | Process exactly 99, 100, and 101 closed bars. | With zero-based `t = len(bars)-1`, bars 1–100 have indices 0–99, produce no external output, and are not HMM-eligible; bar 101 has index 100 and is the first eligible HMM update and external output. Fail on any earlier output or probabilistic inference. | Step 03 §17; Algorithm Decisions §2; Step 04 `process_bar`; architect resolution AR-002. |
| MSTRUCT-T046 | Preserve safe INDETERMINATE internal state during warm-up. | Engine with valid external HMM parameters. | Process bars 1–100. | `process_bar` returns no external output and the internal belief vector remains one-hot `INDETERMINATE`; fail if a non-INDETERMINATE posterior or external output is emitted before bar 101. | Step 03 §17; Step 04 `process_bar`; architect resolution AR-002. |
| MSTRUCT-T047 | Use closed-bar data only. | Closed-bar fixture protocol. | Bars whose timestamp denotes closing time. | All calculations occur once per supplied closed bar; fail if intra-bar or future data is required. | Step 03 §§2, 4, and 18; `OHLCVBar.schema` §12. |
| MSTRUCT-T048 | Prevent swing look-ahead. | Candidate swing fixture. | Process bars incrementally through confirmation. | No confirmed swing exists before the required future closed bars arrive; fail on early confirmation. | Step 03 §§7 and 18. |
| MSTRUCT-T049 | Lock historical feature windows and future volume. | Controlled 10-bar, 5-swing, and volume fixtures. | Alter future OHLCV observations, including volume, while preserving history through `t`. | Features and state at `t` remain unchanged; fail if future price or volume observations affect f1, f2, f4, or any rolling-volume computation. | Step 03 §§6, 12, and 18. |
| MSTRUCT-T050 | Lock active support/resistance for f3 at `t-1`. | Fixture with a level change at `t`. | Compare result against pre-change and post-change levels. | f3 uses only prior levels; fail if current level update leaks into f3. | Step 03 §§12 and 18. |
| MSTRUCT-T051 | Isolate HMM temporal state. | Two identical engine instances. | Same history through `t`; alter observations only after `t`. | Posterior and output at `t` are identical; fail if future observations alter historical belief. | Step 03 §§13, 15, and 18. |
| MSTRUCT-T052 | Isolate state by timeframe. **Blocked by implementation gap.** | Identical instrument with two allowed timeframes. | Interleave independent timeframe streams. | Each timeframe maintains separate buffers, swings, and belief state; fail on cross-contamination. | Step 03 §16; OR-006. |
| MSTRUCT-T053 | Replay identical inputs deterministically without wall-clock dependence. | Two fresh engines and one fixed closed-bar sequence with explicit timestamps. | Run the same sequence at separate execution times. | Identical output, belief vector, regime, events, and serialized state appear at every bar; fail on any divergence or dependence on host wall-clock time. | Step 03 §19; Step 04 `process_bar`. |
| MSTRUCT-T054 | Produce deterministic tie-breaking and invalid-bar behavior. | Equal-price and invalid-bar fixtures. | Repeat equal-high/equal-low and invalid inputs. | Results are identical over replay; fail on non-deterministic selection or error behavior. | Step 03 §§5 and 7; §19. |
| MSTRUCT-T055 | Serialize state for replay. | Engine with non-empty state. | Serialize after a deterministic sequence. | Serialization contains required algorithm state needed for replay comparison; fail if specified state is missing or non-finite. Restoration contract is not specified and is recorded in OR-007. | Step 03 §19. |

### 6.6 Output and Interface Contract Coverage

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T056 | Emit a BeliefState-compliant payload. **Blocked by output-adapter gap.** | Engine output after applicable state. | Map belief output to `BeliefState.schema`. | Required identifiers, timestamp, six bounded probabilities, entropy, regime label, and confidence validate with no extra fields. Step 04 has no specified mapper from its aggregate output. | Step 03 §20; `BeliefState.schema`; Step 02 I03; OR-025. |
| MSTRUCT-T057 | Emit a KeyLevels-compliant payload. **Blocked by output-adapter gap.** | Confirmed swing fixture. | Map level output to `KeyLevels.schema`. | Required identifiers, timeframe, support, resistance, and nullable BOS levels validate with no extra fields. Step 04 has no specified mapper from its aggregate output. | Step 03 §§8 and 20; `KeyLevels.schema`; Step 02 I04; OR-025. |
| MSTRUCT-T058 | Emit a StrategyBias-compliant payload. **Blocked by output-adapter gap.** | Trend and range fixtures. | Map bias output to `StrategyBias.schema`. | Required identifiers, timeframe, all three booleans, and entropy validate with no extra fields. Step 04 has no specified mapper from its aggregate output. | Step 03 §20; `StrategyBias.schema`; Step 02 I06; OR-025. |
| MSTRUCT-T059 | Emit a StructuralAlert-compliant payload. **Blocked by implementation gap.** | BOS and CHoCH event fixtures. | Map event output to `StructuralAlert.schema`. | A `STRUCTURAL_SHIFT` payload includes all required regime, confidence, and reason fields with no extras; fail if Step 04's simplified alert remains. | Step 03 §20; `StructuralAlert.schema`; Step 02 I05; OR-008. |
| MSTRUCT-T060 | Validate the primary market-data interface mapping. **Blocked by contract-mapping gap.** | Canonical `MarketData.schema` candle event. | Route event to MSTRUCT-11 bar input mapping. | Mapping is contract-compliant and supplies all bar requirements; fail if mapping is undocumented or invalid. | Step 02 I01; `MarketData.schema`; OR-009. |
| MSTRUCT-T061 | Validate the SessionLiquidity input contract and fallback behavior. **Blocked by contract/implementation gap.** | Valid and fallback `SessionLiquidity` fixtures. | Supply score and `is_fallback` to the engine boundary. | Required input is validated and its documented fallback is handled; fail if ignored after interface ownership is resolved. | Step 02 I02; `SessionLiquidity.schema`; Step 01 §2; OR-010. |

### 6.7 Performance, Historical, and Evidence Tests

| Test ID | Requirement / behavior under test | Preconditions | Input / stimulus | Expected result and pass / fail criterion | Source requirement reference |
|---|---|---|---|---|---|
| MSTRUCT-T062 | Measure update latency. **Blocked pending benchmark protocol.** | Approved benchmark environment and workload. | Reproducible per-instrument update benchmark. | Record latency and environment metadata only. No Step 03/04 production acceptance threshold is asserted. | Step 03 has no latency threshold; AR-003. |
| MSTRUCT-T063 | Measure regime-label accuracy. **Blocked pending calibration protocol.** | Approved historical dataset and label protocol. | Monthly historical evaluation. | Record the measured accuracy and dataset lineage only. No Step 03/04 acceptance threshold is asserted. | Step 03 has no historical-accuracy threshold; OR-012. |
| MSTRUCT-T064 | Measure false-breakout rate. **Blocked pending calibration protocol.** | Approved event definition and historical dataset. | Thirty-day false-breakout evaluation. | Record the measured rate and protocol only. No Step 03/04 acceptance threshold is asserted. | Step 03 has no false-breakout threshold; AR-003. |
| MSTRUCT-T065 | Produce a reliability diagram for calibration. **Blocked by data dependency.** | Approved labelled regime dataset and binning protocol. | Calibration evaluation. | Reliability artifact is produced and retained; no numerical acceptance criterion is invented. | `SPECIFICATION.md` §§118–121; OR-014. |
| MSTRUCT-T066 | Record evidence-artifact lineage. **Blocked by evidence specification gap.** | Historical/OOS execution. | Collect dataset identifier, label protocol, calibration version, environment, metrics, and review decision. | Artifact is complete against an approved evidence model; current readiness document states targets exist but does not define the artifact contract. | Step 01 §2; `SPECIFICATION.md` §§118–127; OR-015. |
| MSTRUCT-T067 | Measure Brier score. **Blocked pending calibration protocol.** | Approved labelled regime dataset and Brier computation protocol. | Calibration evaluation on the approved data split. | Record the measured Brier score and lineage only. No Step 03/04 acceptance threshold is asserted. | Step 03 has no Brier threshold; OR-023. |
| MSTRUCT-T068 | Measure regime agreement against higher-timeframe consensus. **Blocked pending calibration protocol.** | Approved higher-timeframe consensus definition and labelled dataset. | Historical regime comparison. | Record measured agreement and lineage only. No Step 03/04 acceptance threshold is asserted. | Step 03 has no consensus-accuracy threshold; OR-023. |
| MSTRUCT-T069 | Verify StrategyBias contract mapping without unapproved decision thresholds. | Trend and range fixtures. | Map Step 04 structural-bias output to `StrategyBias.schema`. | Contract fields validate; no probability, entropy, or position-size threshold not present in Step 03/04 is asserted. | Step 03 §20; `StrategyBias.schema`; AR-003. |
| MSTRUCT-T070 | Verify that Breakout ML remains suspended. | Engine with valid external HMM parameters. | Process deterministic closed-bar sequences. | No active ML breakout model, training, inference, or ML-derived output is invoked. | Step 03 §21; Algorithm Decisions §2; AR-003. |
| MSTRUCT-T071 | Validate only the approved SessionLiquidity contract boundary. **Blocked by adapter availability.** | Valid and fallback `SessionLiquidity` fixtures. | Validate the schema independently of any unapproved low-liquidity trading rule. | Required fields and fallback flag validate; no low-liquidity execution constraint, sub-minute rule, or post-halt rule is asserted. | Step 03 §3; `SessionLiquidity.schema`; AR-003. |
| MSTRUCT-T072 | Verify specified serialization output only. **Blocked pending restoration and observability contracts.** | Engine with non-empty state. | Serialize after a deterministic sequence. | Confirm the Step 04 serialization payload is deterministic and available for replay comparison; do not assert an unapproved 200-bar retention, explainability, or observability behavior. | Step 03 §19; OR-021; OR-022. |

## 7. Interface Contract Coverage

The Step 02 compatibility matrix identifies six MSTRUCT-11 interfaces. The canonical schema inventory contains both broad and dedicated forms of several contracts. This specification covers the actual schema definitions and records unresolved mapping inconsistencies rather than choosing an adapter behavior.

| Step 02 ID | Interface | Canonical source reviewed | Test IDs | Coverage status |
|---|---|---|---|---|
| I01 | OHLCVBarStream | `MarketData.schema`, `OHLCVBar.schema` | T001–T006, T060 | Specified; adapter mapping blocked by OR-009. |
| I02 | SessionLiquidity | `SessionLiquidity.schema`, `Context.schema` citation | T061 | Specified; required-consumption and schema citation conflict blocked by OR-010. |
| I03 | BeliefState | `BeliefState.schema` | T056 | Specified. |
| I04 | KeyLevels | `KeyLevels.schema`, `Execution.schema` citation | T057 | Specified; schema citation inconsistency recorded in OR-009. |
| I05 | StructuralAlert | `StructuralAlert.schema` | T059 | Specified; Step 04 output gap recorded in OR-008. |
| I06 | StrategyBias | `StrategyBias.schema` | T058 | Specified. |

## 8. HMM Parameter Contract Coverage

The HMM tests preserve the external-calibration boundary. They validate dimensions, finiteness, row normalization, and positive-definite covariance requirements without defining a new calibration dataset or parameter values.

| Contract requirement | Test IDs | Evidence artifact |
|---|---|---|
| 6×6 non-negative finite transition matrix | T034–T037 | External fixture reference and validation result. |
| Transition rows sum to `1.0 ± 1e-6` | T037 | Validation result. |
| 6×6 finite emission means | T034, T038 | Validation result. |
| Six 6×6 finite positive-definite covariances | T034, T039–T040 | Validation result. |
| Missing or invalid parameters remain safe | T041–T042 | INDETERMINATE output assertion. |
| Frozen runtime filtering and deterministic replay | T043–T044, T053 | Replay comparison and state snapshot. |

## 9. No-Look-Ahead and Temporal Isolation Coverage

The approved algorithm specifies confirmation after `N` bars, closed-bar input, prior-level use for f3, closed higher-timeframe data, and separate timeframe state. Tests T014, T029, and T047–T052 cover these requirements. T049 explicitly locks future volume, and T053 verifies replay equivalence across separate host execution times using the same explicit timestamps.

## 10. Determinism and Replay Coverage

Tests T015–T017, T025, T033, T053–T055, and T072 cover deterministic tie-breaking, event precedence, feature encoding, identical-input replay, invalid-input replay, and state serialization. The Step 03 requirement for state serialization is covered; a deserialization/restoration interface is not specified and is therefore not invented.

## 11. Performance and Historical Evidence Coverage

Tests T062–T068 preserve the measurement requirements without fabricating infrastructure. The current Step 03/04 sources do not define a production latency, accuracy, false-breakout, Brier, or consensus acceptance threshold. Each test therefore records a measurement requirement only and remains blocked until an external calibration/data protocol supplies the required dataset, labels, split, benchmark, and acceptance criteria.

The repository contains no authoritative **Macro-F1** metric or threshold for MSTRUCT-11. No Macro-F1 acceptance test is created.

## 12. Traceability Matrix

| Requirement | Algorithm / contract section | Test ID(s) | Evidence artifact |
|---|---|---|---|
| Schema-valid closed OHLCV input | `OHLCVBar.schema`; Step 03 §3 | T001–T003 | Valid/invalid payload suite. |
| Invalid OHLCV, chronology, TickSize, zero range | Step 03 §5 | T004–T008 | Error-behavior assertions. |
| ATR, ADX, volume average, data-gap recovery | Step 03 §6; Step 01 §3 | T009–T012 | Indicator state comparison; data-gap case remains externally blocked. |
| Fixed swing mechanics and state formation | Step 03 §§7–8 | T013–T019 | Incremental closed-bar replay. |
| BOS, CHoCH, precedence, sweep | Step 03 §§9–11; Decisions §3 | T020–T026 | Structural-event fixtures. |
| Features f1–f6 | Step 03 §12; Decisions §4 | T027–T033 | Feature-vector assertions, including z-scored f4 slope and zero-variance guard. |
| HMM contract, safety, and filtering | Step 03 §§13–15; HMM Contract | T034–T044 | Contract validation and replay artifact. |
| Warm-up | Step 03 §17 | T045–T046 | Boundary replay and architect decision record. |
| Leakage prevention and timeframe isolation | Step 03 §§16 and 18 | T047–T052 | Temporal-isolation replay. |
| Determinism and serialization | Step 03 §19 | T053–T055 | Two-run comparison and snapshot. |
| BeliefState, KeyLevels, StrategyBias, StructuralAlert | Step 03 §20; Step 02 I03–I06 | T056–T059, T069 | JSON-schema validation. |
| MarketData and SessionLiquidity boundaries | Step 02 I01–I02 | T060–T061 | Boundary-adapter validation. |
| Latency, historical validation, calibration evidence | Step 03 §§14–15 and 22; Step 01 §2 | T062–T068 | Benchmark, dataset lineage, metric, and review artifacts. |
| StrategyBias mapping, suspended ML, SessionLiquidity boundary, and serialization | Step 03 §§3, 19–21 | T069–T072 | Contract validation, non-use assertion, or blocked dependency record. |

## 13. Architect Review Resolutions

| Resolution ID | Final resolution | Test impact |
|---|---|---|
| AR-001 | Step 03 explicitly requires duplicate timestamps to overwrite the latest bar. Step 04 replaces the latest accepted bar through deterministic state reconstruction from the retained history; timestamps strictly earlier than the latest remain rejected. | T006 rejects out-of-order input and T007 verifies deterministic duplicate replacement. |
| AR-002 | The 100-bar requirement is retained. With `t = len(bars) - 1`, the first 100 consumed closed bars have indices 0–99, remain internally INDETERMINATE, and produce no external output. Bar 101 has index 100 and is the first HMM-eligible external output. | T045 and T046 verify the complete warm-up policy. |
| AR-003 | Only Step 03/04 requirements govern the active Step 05 scope. Legacy module-specification thresholds and active ML/online-learning descriptions do not create current acceptance criteria where Step 03 suspends or prohibits them. | T062–T068 measure only; T069 tests schema mapping; T070 verifies ML non-use; T071–T072 retain only current contract/state scope. |
| AR-004 | Step 03 explicitly requires f4 to be the z-scored slope of log prices over five confirmed swings. Step 04 uses the least-squares log-price slope divided by the standard deviation of those log prices, with deterministic `0.0` output for zero variance. | T031 verifies the formulation, confirmed-swing-only input, and zero-variance guard. |

## 14. Open Requirements and Specification Gaps

| ID | Description | Source | Classification | Required Action |
|---|---|---|---|---|
| OR-003 | Data gaps greater than 10 bars require reset and re-warm behavior, but Step 04 has no detection/reset logic. | Step 01 readiness requirement; Step 04 evidence | Step 04 implementation gap | Resolve in an approved correction before T012 can pass. |
| OR-004 | Liquidity Sweep is a required Step 03 event, but Step 04 implements BOS and CHoCH only. | Step 03 §11; Step 04 evidence | Step 04 implementation gap | Resolve in an approved correction before T026 can pass. |
| OR-006 | Step 03 requires one state object per timeframe, but Step 04 has one state store and no timeframe partitioning. | Step 03 §16; Step 04 evidence | Step 04 implementation gap | Resolve in an approved correction before T052 can pass. |
| OR-007 | Step 03 requires state serialization for replay but does not define restoration/deserialization or minimum serialized-state completeness. | Step 03 §19 | Specification gap | Define a restoration contract before adding restoration tests. |
| OR-008 | Step 04 emits `{type, direction, price}` while StructuralAlert requires `alert_type`, identifiers, old/new regime, confidence, and reason. | Step 03 §20; `StructuralAlert.schema`; Step 04 evidence | Step 04 implementation gap | Implement an approved direct mapper or adapter before T059 can pass. |
| OR-009 | Input/output adapter ownership between Step 02 interface names and dedicated canonical schemas is not defined. | Step 03 §3 and §20; `OHLCVBar.schema`; `KeyLevels.schema`; Step 04 evidence | Contract gap | Define adapter ownership before T056–T058 and T060 are implemented. |
| OR-010 | SessionLiquidity is a required Step 03 input, but Step 04 does not consume the canonical schema. | Step 03 §3; `SessionLiquidity.schema`; Step 04 evidence | Step 04 implementation gap | Implement the approved dependency and fallback boundary before T061/T071 can pass. |
| OR-012 | Historical regime evaluation needs an approved dataset, labels, split policy, and lineage. | Step 03 §14; Step 03 §22 | Data/calibration dependency | Provide the external evaluation protocol before T063 can execute. |
| OR-014 | Calibration reliability evaluation needs an approved labelled dataset and binning protocol. | Step 03 §14; Step 03 §22 | Data/calibration dependency | Provide the external calibration protocol before T065 can execute. |
| OR-015 | Evidence-artifact fields and acceptance governance are not defined; no Macro-F1 threshold appears in the current Step 03/04 sources. | Step 03 §22; Step 01 evidence statement | Specification gap | Define evidence artifact schema and external calibration acceptance protocol before T066. |
| OR-021 | Bounded state retention is not defined by Step 03 and Step 04 has no bounded buffer policy. | Step 03 §§16 and 19; Step 04 evidence | Specification gap | Define retention policy before any bounded-memory test is added. |
| OR-022 | No observability output contract or owner is defined for explainability/health artifacts. | Step 03 §20; `06_Interfaces/` inventory | Contract gap | Define observability ownership and contract before observability tests are added. |
| OR-023 | Brier score and higher-timeframe-consensus measurements require an external target/consensus definition, dataset, labels, and split. | Step 03 §14; Step 03 §22 | Data/calibration dependency | Provide the external protocol before T067/T068 can execute. |
| OR-025 | Step 04 returns an aggregate output while BeliefState, KeyLevels, and StrategyBias are separate schemas with `additionalProperties: false`; no output-adapter boundary is specified. | Step 03 §20; output schemas; Step 04 evidence | Contract gap | Define direct-emission or adapter ownership before T056–T058 can pass. |

## 15. Step 05 Architect Review Resolution

### Step 04 Behavior Recorded for Test Traceability

| Observed Step 04 behavior | Test-specification treatment | Traceability impact |
|---|---|---|
| Invalid OHLCV validation | Step 04 rejects `high < low` and non-finite OHLCV values before indicator or state mutation, returning deterministic `Invalid OHLCV` / `INDETERMINATE` output. Step 05 defines the required future verification only. | T004 is specified and testable against observed Step 04 behavior; test implementation belongs to Step 06. |
| Rolling volume average | Step 04 maintains `volume_sma` as the simple average of the latest 20 closed-bar volumes. Step 05 defines the required future rolling-window verification only. | T011 is specified and testable against observed Step 04 behavior; test implementation belongs to Step 06. |
| Timestamp, f4, and warm-up semantics | Step 04 rejects only strictly out-of-order timestamps, deterministically replaces a duplicate latest bar, calculates z-scored f4 from confirmed swings, and suppresses external output through warm-up. Step 05 records the expected verification without changing the approved semantics. | T006, T007, T031, T045, and T046 are specified and testable; test implementation belongs to Step 06. |

### Remaining Blocked Dependencies

| Category | Blocked requirement | Why it cannot be safely implemented now |
|---|---|---|
| NOT SPECIFIED / REQUIRES FUTURE ARCHITECTURAL DECISION | Data-gap reset and re-warm (OR-003) | The source does not define gap-detection semantics across allowed timeframes, market closures, or the reset/recovery state contract. |
| NOT SPECIFIED / REQUIRES FUTURE ARCHITECTURAL DECISION | Liquidity Sweep publication (OR-004) | Step 03 defines the detection predicate but not an observable event, feature encoding, state transition, or output mapping for a sweep. |
| NOT SPECIFIED / REQUIRES FUTURE ARCHITECTURAL DECISION | Timeframe partitioning (OR-006) | Step 03 requires isolated state but does not define the multi-timeframe engine lifecycle or routing boundary required to implement it safely. |
| BLOCKED BY EXTERNAL DEPENDENCY | SessionLiquidity consumption (OR-010) | The canonical schema exists, but the SESSION-10 module provides no substantive behavior or adapter ownership for engine consumption and fallback handling. |
| BLOCKED BY EXTERNAL DEPENDENCY | Contract-specific output mapping (OR-008, OR-009, OR-025) | The canonical schemas require payload fields and separation that the aggregate Step 04 output does not define; adapter ownership and regime-transition mapping are external contract decisions. |
| BLOCKED BY EXTERNAL DEPENDENCY | Historical, calibration, and benchmark evidence (OR-012, OR-014, OR-015, OR-023) | Approved datasets, labels, splits, benchmark environment, and calibration acceptance protocol are not present. |
| NOT SPECIFIED / REQUIRES FUTURE ARCHITECTURAL DECISION | Restoration, bounded retention, and observability (OR-007, OR-021, OR-022) | Step 03 requires serialization but does not define restoration, retention capacity, observability owner, or artifact contract. |

**Step 05 Final Decision: STEP 05 FINAL — IMPLEMENTED AND VERIFIED.** The architectural decision remains **APPROVED WITH DOCUMENTED EXTERNAL DEPENDENCIES**. The Step 03 timestamp, f4, and warm-up requirements are traceable through Step 04 implementation and focused tests to their Step 05 IDs. This document records source-defined verification requirements without implementing Step 06 tests or inventing interfaces, state models, thresholds, or calibration data. Remaining blocked requirements are explicitly classified external or specification dependencies.

## 16. Step 05 Exit Criteria

Step 05 is internally consistent and implementation-ready as a test specification: all 72 stable IDs trace to active Step 03/04 requirements, interface obligations, or explicitly classified dependencies; all six Step 02 interfaces are represented; HMM external calibration and safe failure are preserved; and no-look-ahead, determinism, replay, and warm-up semantics are explicit.

The remaining open items block only implementation or execution of the affected tests until an approved correction, contract, specification, or external calibration protocol is available. They do not authorize an untracked interpretation of any requirement.

Step 06 remains **NOT STARTED** and is not authorized by this document. Before any Step 06 work, each selected test must retain its stated traceability, and every blocked test must first receive the required approved dependency.
