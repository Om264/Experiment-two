"""
scscn_runoff_extended.py
========================
Extended SCS-CN module adding:
  - Antecedent Moisture Condition (AMC) adjustments  (AMC-I, AMC-II, AMC-III)
  - Rational Method runoff for comparison
  - Time-Area watershed routing

Reference:
  USDA-NRCS National Engineering Handbook Part 630, Chapters 10 & 16
"""

import numpy as np
from typing import Literal

# ── Core SCS-CN helpers (same as original) ──────────────────────────────────

def calculate_s(CN: float) -> float:
    if not (0 < CN <= 100):
        raise ValueError(f"CN must be in (0, 100]. Got {CN}")
    return 0.0 if CN == 100 else (25400.0 / CN) - 254.0


def calculate_runoff(P: float, CN: float) -> float:
    if P < 0:
        raise ValueError(f"P must be ≥ 0. Got {P}")
    if not (0 < CN <= 100):
        raise ValueError(f"CN must be in (0, 100]. Got {CN}")
    if P == 0:
        return 0.0
    S  = calculate_s(CN)
    Ia = 0.2 * S
    if P <= Ia:
        return 0.0
    Q = (P - Ia) ** 2 / ((P - Ia) + S)
    return min(Q, P)


def calculate_runoff_vectorized(P: np.ndarray, CN: float) -> np.ndarray:
    P  = np.asarray(P, dtype=float)
    S  = calculate_s(CN)
    Ia = 0.2 * S
    Q  = np.where(P > Ia, (P - Ia) ** 2 / np.where(P > Ia, (P - Ia) + S, 1.0), 0.0)
    return np.minimum(Q, P)


# ═══════════════════════════════════════════════════════════════════════════
# EXTENSION 1 — Antecedent Moisture Condition (AMC) Adjustments
# ═══════════════════════════════════════════════════════════════════════════

AMC_TYPE = Literal["AMC-I", "AMC-II", "AMC-III"]

# 5-day antecedent rainfall thresholds (mm), dormant & growing season
AMC_THRESHOLDS = {
    "dormant": {"AMC-I": (None, 12.7), "AMC-II": (12.7, 27.9), "AMC-III": (27.9, None)},
    "growing": {"AMC-I": (None, 35.6), "AMC-II": (35.6, 53.3), "AMC-III": (53.3, None)},
}

def classify_amc(five_day_rainfall_mm: float, season: str = "growing") -> AMC_TYPE:
    """
    Classify Antecedent Moisture Condition from 5-day antecedent rainfall.

    Args:
        five_day_rainfall_mm: Total rainfall (mm) in the previous 5 days.
        season: 'growing' or 'dormant'.

    Returns:
        AMC class string: 'AMC-I', 'AMC-II', or 'AMC-III'.
    """
    season = season.lower()
    if season not in AMC_THRESHOLDS:
        raise ValueError("season must be 'growing' or 'dormant'.")
    thresholds = AMC_THRESHOLDS[season]
    r = five_day_rainfall_mm
    if r < thresholds["AMC-II"][0]:
        return "AMC-I"
    elif r <= thresholds["AMC-III"][0]:
        return "AMC-II"
    else:
        return "AMC-III"


def adjust_cn_for_amc(CN_II: float, amc: AMC_TYPE) -> float:
    """
    Adjust a standard CN (AMC-II) to AMC-I or AMC-III conditions.

    Equations (Chow et al., 1988):
        CN_I  = CN_II / (2.281 - 0.01281 * CN_II)   [dry, low runoff potential]
        CN_III = CN_II / (0.427 + 0.00573 * CN_II)   [wet, high runoff potential]

    Args:
        CN_II: Standard curve number (AMC-II 'average' conditions).
        amc:   Target AMC class ('AMC-I', 'AMC-II', or 'AMC-III').

    Returns:
        float: Adjusted CN value.
    """
    if not (0 < CN_II <= 100):
        raise ValueError(f"CN_II must be in (0, 100]. Got {CN_II}")

    if amc == "AMC-II":
        return CN_II
    elif amc == "AMC-I":
        return CN_II / (2.281 - 0.01281 * CN_II)
    elif amc == "AMC-III":
        cn3 = CN_II / (0.427 + 0.00573 * CN_II)
        return min(cn3, 100.0)
    else:
        raise ValueError(f"Unknown AMC type: {amc}")


def calculate_runoff_with_amc(P: float, CN_II: float, amc: AMC_TYPE) -> dict:
    """
    Full SCS-CN runoff calculation with AMC adjustment.

    Args:
        P:     Rainfall depth (mm).
        CN_II: Standard curve number (AMC-II baseline).
        amc:   Antecedent Moisture Condition class.

    Returns:
        dict with keys: CN_adjusted, S, Ia, Q, amc
    """
    CN_adj = adjust_cn_for_amc(CN_II, amc)
    S      = calculate_s(CN_adj)
    Ia     = 0.2 * S
    Q      = calculate_runoff(P, CN_adj)
    return {"amc": amc, "CN_adjusted": CN_adj, "S": S, "Ia": Ia, "Q": Q}


# ═══════════════════════════════════════════════════════════════════════════
# EXTENSION 2 — Rational Method (for comparison)
# ═══════════════════════════════════════════════════════════════════════════

def rational_method_peak_flow(
    C: float,
    i_mm_per_hr: float,
    A_ha: float,
) -> float:
    """
    Rational Method peak runoff flow rate.

    Formula:
        Q_peak = (C × i × A) / 360      [m³/s]

    where A is in hectares and i is in mm/hr.

    Args:
        C:           Runoff coefficient (dimensionless, 0–1).
        i_mm_per_hr: Rainfall intensity (mm/hr) for the design storm.
        A_ha:        Watershed area (hectares).

    Returns:
        float: Peak discharge in m³/s.
    """
    if not (0 <= C <= 1):
        raise ValueError(f"Runoff coefficient C must be in [0, 1]. Got {C}")
    if i_mm_per_hr < 0:
        raise ValueError("Rainfall intensity must be ≥ 0.")
    if A_ha <= 0:
        raise ValueError("Watershed area must be > 0.")
    return (C * i_mm_per_hr * A_ha) / 360.0


def rational_runoff_depth(C: float, P: float) -> float:
    """
    Convert Rational Method coefficient to runoff depth for comparison with SCS-CN.

    Q_depth = C × P   [mm]

    Args:
        C: Runoff coefficient (0–1).
        P: Rainfall depth (mm).

    Returns:
        float: Runoff depth (mm).
    """
    return C * P


# Typical C values by land use (for comparison table)
RATIONAL_C_VALUES = {
    "Woods (good)"          : 0.10,
    "Pasture (fair)"        : 0.25,
    "Cultivated (row crops)": 0.40,
    "Urban (residential)"   : 0.55,
    "Urban (commercial)"    : 0.75,
    "Paved areas"           : 0.90,
}

# Approximate CN-to-C mapping for overlay comparison
CN_TO_C_APPROX = {60: 0.10, 70: 0.25, 80: 0.40, 90: 0.55, 95: 0.75, 100: 0.90}


# ═══════════════════════════════════════════════════════════════════════════
# EXTENSION 3 — Time-Area Watershed Routing
# ═══════════════════════════════════════════════════════════════════════════

def time_area_routing(
    rainfall_mm: np.ndarray,
    CN: float,
    time_area_curve: np.ndarray,
    dt_hr: float = 1.0,
    watershed_area_km2: float = 10.0,
) -> dict:
    """
    Route rainfall excess through a watershed using the Time-Area method.

    Concept:
        The watershed is divided into isochrone zones. Each zone contributes
        runoff that arrives at the outlet at a known lag time. The outlet
        hydrograph is the convolution of runoff excess with the time-area histogram.

    Args:
        rainfall_mm:        1-D array of rainfall depths per time step (mm).
        CN:                 Curve Number for runoff calculation.
        time_area_curve:    1-D array of fractional watershed area contributing
                            at each successive time step (must sum to 1.0).
        dt_hr:              Time step duration in hours (default 1.0 hr).
        watershed_area_km2: Total watershed area in km² (default 10 km²).

    Returns:
        dict with keys:
            'time_hr'      : time axis (hours)
            'rainfall_mm'  : input rainfall per step
            'runoff_mm'    : runoff excess per step
            'discharge_m3s': routed discharge hydrograph (m³/s)
    """
    rainfall_mm     = np.asarray(rainfall_mm, dtype=float)
    time_area_curve = np.asarray(time_area_curve, dtype=float)

    # Normalise time-area curve
    time_area_curve = time_area_curve / time_area_curve.sum()

    n_steps = len(rainfall_mm)
    n_ta    = len(time_area_curve)

    # Step 1 — convert to cumulative rainfall and extract runoff excess
    cumulative_P  = np.cumsum(rainfall_mm)
    cumulative_Q  = np.array([calculate_runoff(P, CN) for P in cumulative_P])
    runoff_excess = np.diff(np.concatenate([[0.0], cumulative_Q]))   # per-step runoff

    # Step 2 — convolve runoff excess with time-area histogram
    n_total    = n_steps + n_ta - 1
    discharge  = np.zeros(n_total)

    for t, q in enumerate(runoff_excess):
        if q > 0:
            # Distribute q across time-area bins
            # Convert mm of runoff over watershed area to m³/s
            volume_m3 = (q / 1000.0) * (watershed_area_km2 * 1e6)  # m³
            flow_m3s  = (volume_m3 * time_area_curve) / (dt_hr * 3600.0)
            discharge[t: t + n_ta] += flow_m3s

    time_axis = np.arange(n_total) * dt_hr

    return {
        "time_hr"      : time_axis,
        "rainfall_mm"  : rainfall_mm,
        "runoff_mm"    : runoff_excess,
        "discharge_m3s": discharge,
    }


def generate_synthetic_time_area(n_zones: int = 6, shape: str = "bell") -> np.ndarray:
    """
    Generate a synthetic time-area histogram.

    Args:
        n_zones: Number of isochrone zones.
        shape:   'bell' (typical natural watershed) or 'linear' (uniform).

    Returns:
        np.ndarray: Fractional area per zone (sums to 1.0).
    """
    if shape == "bell":
        x   = np.linspace(0, 1, n_zones)
        ta  = np.exp(-((x - 0.4) ** 2) / (2 * 0.2 ** 2))
    elif shape == "linear":
        ta = np.ones(n_zones)
    else:
        raise ValueError("shape must be 'bell' or 'linear'.")
    return ta / ta.sum()


# ── Quick demo when run directly ─────────────────────────────────────────────
if __name__ == "__main__":
    print("\n── AMC Adjustment Demo ────────────────────────────────────────")
    CN_II = 80
    P     = 50.0
    for amc in ("AMC-I", "AMC-II", "AMC-III"):
        r = calculate_runoff_with_amc(P, CN_II, amc)
        print(f"  {amc}: CN={r['CN_adjusted']:.1f}, Ia={r['Ia']:.1f} mm, Q={r['Q']:.2f} mm")

    print("\n── Time-Area Routing Demo ─────────────────────────────────────")
    rain = np.array([0, 5, 20, 35, 25, 10, 5, 0], dtype=float)
    ta   = generate_synthetic_time_area(n_zones=5)
    result = time_area_routing(rain, CN=80, time_area_curve=ta)
    peak_q = result["discharge_m3s"].max()
    print(f"  Peak discharge: {peak_q:.3f} m³/s")
    print(f"  Time to peak  : {result['time_hr'][result['discharge_m3s'].argmax()]:.1f} hr")
