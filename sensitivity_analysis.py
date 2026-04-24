"""
sensitivity_analysis.py
========================
Sensitivity analysis of SCS-CN runoff model.

Generates two publication-quality figures:
    1. CN Sensitivity Plot  — Q vs CN for fixed P = 50 mm
    2. Rainfall vs Runoff   — Q vs P for multiple CN values (runoff_comparison.png)

Run:
    python sensitivity_analysis.py
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from scscn_runoff import calculate_runoff, calculate_runoff_vectorized

# ── Styling ─────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family"    : "DejaVu Sans",
    "font.size"      : 11,
    "axes.titlesize" : 13,
    "axes.labelsize" : 12,
    "legend.fontsize": 10,
    "grid.alpha"     : 0.35,
    "figure.dpi"     : 150,
})

LAND_USE_LABELS = {
    60 : "Woods\n(good)",
    70 : "Pasture\n(fair)",
    80 : "Cultivated\n(straight row)",
    90 : "Urban\n(residential)",
    95 : "Urban\n(dense)",
    100: "Paved\n(impervious)",
}

CN_PALETTE = {
    60 : "#2ca02c",   # green
    70 : "#98df8a",   # light green
    80 : "#ff7f0e",   # orange
    90 : "#d62728",   # red
    95 : "#9467bd",   # purple
    100: "#1f77b4",   # blue
}

# ── Part 3-A: CN Sensitivity Bar/Line Plot ───────────────────────────────────
def plot_cn_sensitivity(fixed_P: float = 50.0, save: bool = False) -> None:
    """
    Plot runoff Q against CN for a fixed rainfall P.

    Observations documented at the bottom of the function.
    """
    CN_values = [60, 70, 80, 90, 95, 100]
    Q_values  = [calculate_runoff(fixed_P, CN) for CN in CN_values]

    fig, ax = plt.subplots(figsize=(8, 5))
    colors = [CN_PALETTE[cn] for cn in CN_values]

    bars = ax.bar(
        [str(cn) for cn in CN_values], Q_values,
        color=colors, edgecolor="white", linewidth=1.2, width=0.6
    )

    # Annotate bars with Q value
    for bar, q in zip(bars, Q_values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.4,
            f"{q:.1f} mm",
            ha="center", va="bottom", fontsize=9.5, fontweight="bold"
        )

    # Reference line: total rainfall
    ax.axhline(fixed_P, color="steelblue", linestyle="--", linewidth=1.5,
               label=f"Total rainfall P = {fixed_P} mm")

    ax.set_xlabel("Curve Number (CN)")
    ax.set_ylabel("Runoff Depth Q (mm)")
    ax.set_title(f"SCS-CN Sensitivity Analysis\nRunoff vs. Curve Number  (P = {fixed_P} mm)")
    ax.legend()
    ax.grid(axis="y", linestyle="--")
    ax.set_ylim(0, fixed_P * 1.15)

    plt.tight_layout()
    if save:
        plt.savefig("cn_sensitivity.png", bbox_inches="tight")
        print("Saved: cn_sensitivity.png")
    plt.show()

    # ── Observations ──────────────────────────────────────────────────────────
    print("\n── CN Sensitivity Observations ──────────────────────────────────")
    print(f"  Fixed rainfall P = {fixed_P} mm")
    for cn, q in zip(CN_values, Q_values):
        ratio = (q / fixed_P) * 100
        print(f"  CN = {cn:3d} │ Q = {q:5.2f} mm │ Runoff ratio = {ratio:5.1f}%"
              f"  [{LAND_USE_LABELS[cn].replace(chr(10), ' ')}]")
    print()
    print("  Key Insights:")
    print("  ① Runoff increases non-linearly with CN.")
    print("  ② Woods (CN=60) retains most water — only "
          f"{Q_values[0]:.1f}/{fixed_P} mm becomes runoff.")
    print("  ③ Impervious surfaces (CN=100): all rainfall becomes runoff.")
    print("  ④ Urban development (CN 60→90) more than triples runoff volume.")
    print("─" * 60)


# ── Part 3-B: Rainfall vs Runoff Comparison Plot ────────────────────────────
def plot_runoff_comparison(save: bool = True) -> None:
    """
    Plot runoff depth (Q) vs rainfall depth (P) for several CN values.
    This is the required 'runoff_comparison.png' deliverable.
    """
    CN_list  = [60, 70, 80, 90, 95, 100]
    P_range  = np.linspace(0, 150, 500)   # 0 – 150 mm rainfall

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("SCS-CN Runoff Model — Rainfall vs Runoff Comparison",
                 fontsize=14, fontweight="bold", y=1.01)

    # ── Left panel: Q vs P for each CN ──────────────────────────────────────
    ax1 = axes[0]
    for CN in CN_list:
        Q_arr = calculate_runoff_vectorized(P_range, CN)
        ax1.plot(P_range, Q_arr,
                 color=CN_PALETTE[CN], linewidth=2,
                 label=f"CN = {CN}")

    # 1:1 line (Q = P, theoretical maximum)
    ax1.plot(P_range, P_range, "k--", linewidth=1.2, alpha=0.5,
             label="Q = P (max)")
    ax1.fill_between(P_range, P_range, alpha=0.04, color="gray")

    ax1.set_xlabel("Rainfall Depth P (mm)")
    ax1.set_ylabel("Runoff Depth Q (mm)")
    ax1.set_title("Runoff Depth vs Rainfall by CN Value")
    ax1.legend(loc="upper left", framealpha=0.9)
    ax1.grid(True, linestyle="--")
    ax1.set_xlim(0, 150)
    ax1.set_ylim(0, 150)

    # Marker at textbook point (P=50, CN=80)
    Q_ref = calculate_runoff(50, 80)
    ax1.annotate(
        f"P=50, CN=80\nQ≈{Q_ref:.1f} mm",
        xy=(50, Q_ref), xytext=(65, Q_ref - 5),
        arrowprops=dict(arrowstyle="->", color="black"),
        fontsize=9, color="black",
        bbox=dict(boxstyle="round,pad=0.3", fc="lightyellow", ec="gray"),
    )

    # ── Right panel: Runoff Ratio (Q/P) vs P ────────────────────────────────
    ax2 = axes[1]
    P_nz = P_range[P_range > 0]   # avoid division by zero

    for CN in CN_list:
        Q_arr  = calculate_runoff_vectorized(P_nz, CN)
        ratio  = Q_arr / P_nz * 100
        ax2.plot(P_nz, ratio,
                 color=CN_PALETTE[CN], linewidth=2,
                 label=f"CN = {CN}")

    ax2.axhline(100, color="black", linestyle="--", linewidth=1.2, alpha=0.5,
                label="100% runoff limit")
    ax2.set_xlabel("Rainfall Depth P (mm)")
    ax2.set_ylabel("Runoff Ratio Q/P (%)")
    ax2.set_title("Runoff Ratio vs Rainfall by CN Value")
    ax2.legend(loc="lower right", framealpha=0.9)
    ax2.grid(True, linestyle="--")
    ax2.set_xlim(0, 150)
    ax2.set_ylim(0, 105)
    ax2.yaxis.set_major_formatter(ticker.PercentFormatter())

    plt.tight_layout()
    if save:
        plt.savefig("runoff_comparison.png", bbox_inches="tight", dpi=150)
        print("Saved: runoff_comparison.png")
    plt.show()


# ── Part 3-C: Tabular Sensitivity Summary ───────────────────────────────────
def print_sensitivity_table(fixed_P: float = 50.0) -> None:
    """Print a formatted table of runoff results for the CN sensitivity analysis."""
    CN_list = [60, 70, 80, 90, 95, 100]

    print("\n" + "=" * 65)
    print(f"  Sensitivity Analysis Table  |  Fixed P = {fixed_P} mm")
    print("=" * 65)
    print(f"  {'CN':>5} │ {'S (mm)':>8} │ {'Ia (mm)':>8} │ {'Q (mm)':>8} │ {'Q/P (%)':>8}")
    print("  " + "─" * 59)

    from scscn_runoff import calculate_s, calculate_initial_abstraction
    for CN in CN_list:
        S  = calculate_s(CN)
        Ia = calculate_initial_abstraction(S)
        Q  = calculate_runoff(fixed_P, CN)
        ratio = (Q / fixed_P) * 100 if fixed_P > 0 else 0
        print(f"  {CN:>5} │ {S:>8.2f} │ {Ia:>8.2f} │ {Q:>8.2f} │ {ratio:>7.1f}%")

    print("=" * 65 + "\n")


# ── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n  Running SCS-CN Sensitivity Analysis …\n")
    print_sensitivity_table(fixed_P=50.0)
    plot_cn_sensitivity(fixed_P=50.0, save=True)
    plot_runoff_comparison(save=True)
    print("\n  ✅  Analysis complete. Plots saved.")
