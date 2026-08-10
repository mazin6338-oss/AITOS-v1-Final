# AITOS-MSTRUCT-11: HMM Parameter Contract

## Overview
This document specifies the required format and mathematical constraints for the HMM parameters used by the Market Structure Engine. These parameters must be calibrated offline (e.g., via Baum-Welch) and supplied to the engine at runtime.

## Parameter Specification

### 1. Transition Matrix (A)
- **Format**: 6x6 Matrix (List of Lists or NumPy array).
- **Constraints**:
    - All values must be non-negative.
    - Every row must sum to 1.0 ($\pm 1e-6$).
    - All values must be finite (No NaN/Inf).
- **State Mapping**:
    1. UPTREND
    2. DOWNTREND
    3. RANGE
    4. BREAKOUT_UP
    5. BREAKOUT_DOWN
    6. INDETERMINATE

### 2. Gaussian Emission Means ($\mu$)
- **Format**: 6 regimes x 6 features Matrix.
- **Constraints**:
    - All values must be finite.
- **Feature Mapping**:
    - f1: HH Ratio
    - f2: HL Ratio
    - f3: Range Position
    - f4: Slope
    - f5: ADX
    - f6: Structural Event

### 3. Gaussian Emission Covariances ($\Sigma$)
- **Format**: 6 regimes x (6x6) Matrices.
- **Constraints**:
    - Must be positive definite (Determinant > 0).
    - All values must be finite.

## Runtime Enforcement
The `MStructEngine` performs strict validation of these parameters during initialization. If any parameter fails validation, the engine will remain in the `INDETERMINATE` state for all bars and will not perform probabilistic inference.
