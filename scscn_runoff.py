"""
SCS-CN Runoff Calculation Module
=================================
Implements the Soil Conservation Service Curve Number (SCS-CN) method
for estimating direct runoff depth from rainfall depth.

References:
    - USDA-NRCS, National Engineering Handbook, Part 630, Chapter 10
    - SCS (1972). National Engineering Handbook, Section 4: Hydrology.
"""

import numpy as np


def calculate_s(CN: float) -> float:
    """
    Calculate potential maximum retention (S) from Curve Number (CN).

    Formula:
        S = (25400 / CN) - 254   [in mm]

    Args:
        CN (float): Curve Number, must be in range (0, 100].

    Returns:
        float: Potential maximum retention S in millimetres.

    Raises:
        ValueError: If CN is out of the valid range (0, 100].
    """
    if not (0 < CN <= 100):
        raise ValueError(f"CN must be in range (0, 100]. Got: {CN}")
    if CN == 100:
        return 0.0  # Impervious surface – no retention
    return (25400.0 / CN) - 254.0


def calculate_initial_abstraction(S: float) -> float:
    """
    Calculate initial abstraction (Ia) from potential maximum retention (S).

    Formula:
        Ia = 0.2 * S

    Args:
        S (float): Potential maximum retention in mm.

    Returns:
        float: Initial abstraction Ia in mm.
    """
    return 0.2 * S


def calculate_runoff(P: float, CN: float) -> float:
    """
    Calculate direct runoff depth using the SCS-CN method.

    Formula:
        S  = (25400 / CN) - 254
        Ia = 0.2 * S
        Q  = (P - Ia)² / (P - Ia + S)   if P > Ia
        Q  = 0                            if P ≤ Ia

    Physical constraints enforced:
        - Q = 0            when P ≤ Ia  (no runoff before initial abstraction)
        - Q ≤ P            always       (runoff cannot exceed rainfall)
        - CN = 100 → S = 0, Ia = 0, Q = P  (fully impervious)

    Args:
        P  (float): Rainfall depth in millimetres. Must be ≥ 0.
        CN (float): Curve Number in range (0, 100].

    Returns:
        float: Runoff depth Q in millimetres.

    Raises:
        ValueError: If P < 0 or CN is outside (0, 100].

    Examples:
        >>> round(calculate_runoff(50, 80), 2)
        13.8
        >>> calculate_runoff(0, 75)
        0.0
        >>> calculate_runoff(5, 80)   # P < Ia → no runoff
        0.0
    """
    # --- Input validation ---
    if P < 0:
        raise ValueError(f"Rainfall P must be ≥ 0. Got: {P}")
    if not (0 < CN <= 100):
        raise ValueError(f"CN must be in range (0, 100]. Got: {CN}")

    # --- Zero-rainfall short-circuit ---
    if P == 0:
        return 0.0

    # --- Derived parameters ---
    S: float = calculate_s(CN)
    Ia: float = calculate_initial_abstraction(S)

    # --- Boundary condition: no runoff before initial abstraction is satisfied ---
    if P <= Ia:
        return 0.0

    # --- SCS-CN runoff equation ---
    numerator: float = (P - Ia) ** 2
    denominator: float = (P - Ia) + S
    Q: float = numerator / denominator

    # --- Physical constraint: runoff cannot exceed rainfall ---
    Q = min(Q, P)

    return Q


def calculate_runoff_vectorized(P: np.ndarray, CN: float) -> np.ndarray:
    """
    Vectorised version of calculate_runoff for arrays of rainfall values.

    Args:
        P  (np.ndarray): Array of rainfall depths in mm (all values ≥ 0).
        CN (float):      Curve Number in range (0, 100].

    Returns:
        np.ndarray: Array of runoff depths Q in mm.
    """
    P = np.asarray(P, dtype=float)
    S = calculate_s(CN)
    Ia = calculate_initial_abstraction(S)

    Q = np.where(
        P > Ia,
        (P - Ia) ** 2 / ((P - Ia) + S),
        0.0,
    )

    # Enforce Q ≤ P
    Q = np.minimum(Q, P)
    return Q


# ── Quick self-check when run directly ─────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  SCS-CN Runoff Calculator — Quick Verification")
    print("=" * 55)

    # Textbook verification: P=50 mm, CN=80 → Q ≈ 13.8 mm
    P_test, CN_test = 50.0, 80
    Q_result = calculate_runoff(P_test, CN_test)

    S_val  = calculate_s(CN_test)
    Ia_val = calculate_initial_abstraction(S_val)

    print(f"\n  Input  : P = {P_test} mm,  CN = {CN_test}")
    print(f"  S      : {S_val:.4f} mm")
    print(f"  Ia     : {Ia_val:.4f} mm")
    print(f"  Q      : {Q_result:.4f} mm")
    print(f"  Q ≤ P  : {Q_result <= P_test} ✓")
    print(f"\n  Expected Q ≈ 13.8 mm  →  {'PASS ✓' if abs(Q_result - 13.8) < 0.05 else 'FAIL ✗'}")
    print("=" * 55)
