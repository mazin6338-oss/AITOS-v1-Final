# AITOS-MSTRUCT-11 Changelog

## [1.0.1] - 2026-12-19 (A1 correction)

### Fixed
- Structural trend never left RANGE, so CHoCH was unreachable and StrategyBias was constant. The first BOS in RANGE now sets the trend (ALGORITHM_DECISIONS.md Sec. 6).
- BOS was emitted on every bar closing beyond the last swing; each confirmed swing can now be broken at most once.
- Extreme and key-swing tracking now restart on every trend change.
- HMM correction underflowed to a uniform belief (reported as UPTREND) when features were far from all emission means; the correction is now computed in log space.

### Added
- Six regression tests in tests/test_engine.py (22 tests total, all passing).
