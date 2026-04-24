# Prompt Log — Experiment 2: SCS-CN Runoff Calculation
**Course:** AI-Augmented Software Engineering  
**Week:** 5 | Session B  
**Student:** [Your Name]  
**Date:** 2026-04-24

---

## Overview

This log documents all AI interactions used during Experiment 2. The experiment involves implementing the Soil Conservation Service Curve Number (SCS-CN) method for estimating direct runoff from rainfall data in Python.

---

## Interaction 1 — Formula Implementation (Part 1)

**Prompt Submitted:**
```
I am implementing the SCS-CN runoff calculation method. Please write a Python function
calculate_runoff(P, CN) that:
1. Calculates S using: S = (25400 / CN) - 254
2. Calculates Ia = 0.2 * S
3. Returns Q = 0 if P < Ia
4. Otherwise returns Q = (P - Ia)² / (P - Ia + S)
5. Ensures Q never exceeds P
Include docstring and type hints.
```

**AI Output Summary:**
The AI produced a Python function implementing the SCS-CN formula. It included:
- Helper functions `calculate_s()` and `calculate_initial_abstraction()` for modularity
- Full type hints (`float` parameters and return values)
- NumPy-based vectorised version `calculate_runoff_vectorized()` for array inputs
- Input validation using `ValueError` for out-of-range CN or negative P

**Errors Found / Corrections Made:**
- The initial AI draft did not raise a `ValueError` for CN = 0 (division by zero in S formula). This was identified during boundary condition testing and corrected by adding explicit validation: `if not (0 < CN <= 100): raise ValueError(...)`.
- The special case CN = 100 (impervious, S = 0, Ia = 0) was handled separately to avoid division-by-zero in the S calculation. Correction: return `S = 0.0` when CN = 100 before computing the formula.
- The vectorised version initially produced a `RuntimeWarning` for the division when P = 0 and S = 0; resolved using `np.where()` to avoid evaluating the expression for those indices.

**Validation:**
- Textbook verification: P = 50 mm, CN = 80 → Q = 13.80 mm ✓ (expected ≈ 13.8 mm)

---

## Interaction 2 — Test Suite (Part 2)

**Prompt Submitted:**
```
Write a comprehensive unittest test suite for the SCS-CN calculate_runoff(P, CN) function.
Include tests for:
- P = 0 (no runoff)
- P < Ia (no runoff)
- P = Ia (boundary, no runoff)
- Normal case: P=50mm, CN=80 → Q ≈ 13.8 mm
- CN = 100 (impervious, Q should equal P)
- Q ≤ P for all cases
- Invalid inputs (negative P, CN=0, CN>100)
```

**AI Output Summary:**
The AI generated a `unittest`-based test file with three test classes:
- `TestCalculateS` — tests for the potential maximum retention helper
- `TestCalculateInitialAbstraction` — tests for the Ia helper
- `TestCalculateRunoff` — 12 test methods covering all required boundary conditions plus additional physical correctness checks

**Errors Found / Corrections Made:**
- One AI-generated test incorrectly assumed `calculate_runoff(Ia_exact, CN) > 0`; corrected to `== 0` since the boundary condition is `P ≤ Ia → Q = 0` (inclusive).
- A test for "higher CN → more runoff" initially used strict `<` comparison; corrected to `≤` to handle numerical precision at CN transitions.

**Test Results:**
```
Ran 21 tests in 0.002s
OK — 21/21 tests passed ✅
```

---

## Interaction 3 — Sensitivity Analysis & Visualisation (Part 3)

**Prompt Submitted:**
```
Write Python code using matplotlib to:
1. Fix P = 50mm and calculate Q for CN = [60, 70, 80, 90, 95, 100]
2. Create a bar chart of CN vs Q with value annotations
3. Create a two-panel figure:
   - Left: Rainfall (P) vs Runoff (Q) line plot for each CN value (0-150 mm range)
   - Right: Runoff ratio (Q/P %) vs Rainfall for each CN value
4. Save the comparison figure as runoff_comparison.png
5. Print a formatted sensitivity analysis table
```

**AI Output Summary:**
The AI generated a well-structured `sensitivity_analysis.py` with:
- `plot_cn_sensitivity()` — bar chart of Q vs CN with annotations and observation printout
- `plot_runoff_comparison()` — dual-panel comparison figure saved as PNG
- `print_sensitivity_table()` — tabular summary of S, Ia, Q, Q/P(%) for each CN
- Vectorised NumPy computation for smooth curves

**Errors Found / Corrections Made:**
- The initial code caused a `RuntimeWarning: invalid value encountered in divide` for P = 0 in the vectorised path. Fixed using `np.where()` to conditionally compute the formula only where P > Ia.
- The annotation for the textbook point (P=50, CN=80) was initially overlapping the curve. Adjusted `xytext` offset for clarity.

**Observations from Sensitivity Analysis:**

| CN  | Land Use (approx.)        | Q (mm) | Q/P (%) |
|-----|--------------------------|--------|---------|
| 60  | Woods, good condition     |  1.40  |   2.8%  |
| 70  | Pasture, fair condition   |  5.81  |  11.6%  |
| 80  | Cultivated, straight row  | 13.80  |  27.6%  |
| 90  | Urban, residential        | 27.11  |  54.2%  |
| 95  | Urban, dense / commercial | 36.90  |  73.8%  |
| 100 | Paved / impervious        | 50.00  | 100.0%  |

**Key Physical Observations:**
1. **Non-linear relationship:** Runoff increases non-linearly with CN. Doubling CN from 50→100 produces far more than twice the runoff.
2. **Land-use impact:** Urbanisation (CN 60→90) increases runoff by ~20x, demonstrating the dramatic hydrological impact of development.
3. **Asymptotic behaviour:** As P → ∞, the Q/P ratio approaches 100% for all CN values (storage S becomes negligible relative to P).
4. **Threshold behaviour:** For low-CN surfaces (CN=60), significant rainfall (>33 mm) is needed before substantial runoff begins, due to the large initial abstraction Ia.

---

## Interaction 4 — Physical Validation (Part 4)

**Prompt Submitted:**
```
Review the calculate_runoff implementation for physical correctness. Verify:
1. Q = 0 when P ≤ Ia
2. Q ≤ P always holds
3. Higher CN always produces higher Q for same P
4. CN = 100 produces Q = P exactly
```

**AI Output Summary:**
The AI confirmed all four constraints are satisfied by the implementation and explained the mathematical reasoning for each.

**Validation Results:**

| Constraint                      | Status |
|---------------------------------|--------|
| Q = 0 when P = 0                | ✅ PASS |
| Q = 0 when P < Ia               | ✅ PASS |
| Q = 0 when P = Ia               | ✅ PASS |
| Q ≤ P for all valid inputs      | ✅ PASS |
| Higher CN → higher Q            | ✅ PASS |
| CN = 100 → Q = P (impervious)   | ✅ PASS |
| Textbook: P=50, CN=80 → Q=13.8  | ✅ PASS |
| Q ≥ 0 always                    | ✅ PASS |

---

## Summary of AI Errors Found

| #  | Error Description                                      | Correction Applied                          |
|----|--------------------------------------------------------|---------------------------------------------|
| 1  | Missing ValueError for CN = 0 (division by zero risk)  | Added explicit input validation             |
| 2  | CN = 100 caused S formula to yield 0.0 incorrectly     | Added special case: return S = 0.0 directly |
| 3  | Vectorised divide-by-zero RuntimeWarning at P = 0      | Used np.where() for conditional evaluation  |
| 4  | Boundary test used wrong comparison (> instead of ==)  | Corrected to assertEqual(Q, 0.0)            |
| 5  | Annotation overlap in matplotlib output                | Adjusted xytext offset coordinates          |

---

## Lessons Learned

- **AI is fast but not always physically aware.** Boundary conditions (CN=0, CN=100, P=0) must always be tested explicitly.
- **Domain knowledge is essential for validation.** The textbook expected value (Q ≈ 13.8 mm) was the single most important check.
- **Prompting specificity matters.** Including the exact mathematical formulas and constraints in the prompt resulted in more accurate code than a vague description.
- **Vectorised implementation requires extra care.** NumPy's element-wise operations can produce warnings/errors at boundary values that scalar implementations avoid.

---

*End of Prompt Log*
