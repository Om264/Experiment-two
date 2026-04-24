"""
generate_all_plots.py
=====================
Generates all required and extended experiment plots:
  1. runoff_comparison.png   — CN comparison (required deliverable)
  2. amc_comparison.png      — AMC-I / II / III sensitivity
  3. watershed_routing.png   — Time-area routed hydrograph
  4. method_comparison.png   — SCS-CN vs Rational Method
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyArrowPatch

import sys
sys.path.insert(0, "/home/claude")
from scscn_runoff import calculate_runoff, calculate_runoff_vectorized
from scscn_runoff_extended import (
    calculate_runoff_with_amc, adjust_cn_for_amc,
    rational_runoff_depth, CN_TO_C_APPROX,
    time_area_routing, generate_synthetic_time_area,
)

# ── Global style ─────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family"    : "DejaVu Sans",
    "font.size"      : 11,
    "axes.titlesize" : 13,
    "axes.labelsize" : 11.5,
    "legend.fontsize": 9.5,
    "axes.spines.top"  : False,
    "axes.spines.right": False,
    "grid.alpha"     : 0.3,
    "figure.dpi"     : 160,
})

CN_PALETTE = {60:"#27ae60", 70:"#82c341", 80:"#f39c12",
              90:"#e74c3c", 95:"#8e44ad", 100:"#2980b9"}
AMC_PALETTE = {"AMC-I":"#3498db", "AMC-II":"#e67e22", "AMC-III":"#e74c3c"}

OUT = "/mnt/user-data/outputs"


# ════════════════════════════════════════════════════════════════════════════
# PLOT 1 — Required: runoff_comparison.png  (CN Sensitivity)
# ════════════════════════════════════════════════════════════════════════════
def plot_runoff_comparison():
    CN_list = [60, 70, 80, 90, 95, 100]
    P_range = np.linspace(0, 150, 600)

    fig = plt.figure(figsize=(16, 12))
    fig.patch.set_facecolor("#0f1117")
    gs  = gridspec.GridSpec(2, 2, figure=fig, hspace=0.38, wspace=0.32)

    DARK   = "#0f1117"
    PANEL  = "#1a1d27"
    TEXT   = "#e8eaf0"
    GRID   = "#2a2d3a"
    ACCENT = "#4fc3f7"

    title_kw  = dict(color=TEXT, fontsize=13, fontweight="bold", pad=10)
    label_kw  = dict(color=TEXT, fontsize=11)
    tick_kw   = dict(colors=TEXT)

    def style_ax(ax):
        ax.set_facecolor(PANEL)
        for spine in ax.spines.values():
            spine.set_color(GRID)
        ax.tick_params(colors=TEXT, which="both")
        ax.xaxis.label.set_color(TEXT)
        ax.yaxis.label.set_color(TEXT)
        ax.grid(True, color=GRID, linestyle="--", linewidth=0.7)
        ax.title.set_color(TEXT)

    fig.suptitle("SCS-CN Runoff Model — Curve Number Comparison Dashboard",
                 fontsize=16, fontweight="bold", color=ACCENT, y=0.98)

    # ── Panel A: Q vs P line chart ───────────────────────────────────────────
    ax1 = fig.add_subplot(gs[0, 0])
    for CN in CN_list:
        Q = calculate_runoff_vectorized(P_range, CN)
        ax1.plot(P_range, Q, color=CN_PALETTE[CN], linewidth=2.2, label=f"CN = {CN}")
    ax1.plot(P_range, P_range, "w--", lw=1.2, alpha=0.4, label="Q = P (max)")
    Q_ref = calculate_runoff(50, 80)
    ax1.annotate(f"P=50, CN=80\nQ≈{Q_ref:.1f} mm",
                 xy=(50, Q_ref), xytext=(68, Q_ref - 8),
                 arrowprops=dict(arrowstyle="->", color="white", lw=1.2),
                 fontsize=8.5, color="white",
                 bbox=dict(boxstyle="round,pad=0.3", fc="#2c2f3f", ec=ACCENT, lw=1))
    ax1.set_xlabel("Rainfall P (mm)", **label_kw)
    ax1.set_ylabel("Runoff Q (mm)", **label_kw)
    ax1.set_title("Runoff Depth vs Rainfall by CN", **title_kw)
    ax1.legend(loc="upper left", framealpha=0.2, facecolor=PANEL, edgecolor=GRID,
               labelcolor=TEXT)
    ax1.set_xlim(0, 150); ax1.set_ylim(0, 155)
    style_ax(ax1)

    # ── Panel B: Runoff ratio Q/P % ──────────────────────────────────────────
    ax2 = fig.add_subplot(gs[0, 1])
    P_nz = P_range[P_range > 1]
    for CN in CN_list:
        Q     = calculate_runoff_vectorized(P_nz, CN)
        ratio = Q / P_nz * 100
        ax2.plot(P_nz, ratio, color=CN_PALETTE[CN], linewidth=2.2, label=f"CN = {CN}")
    ax2.axhline(100, color="white", linestyle="--", lw=1.2, alpha=0.4)
    ax2.set_xlabel("Rainfall P (mm)", **label_kw)
    ax2.set_ylabel("Runoff Ratio Q/P (%)", **label_kw)
    ax2.set_title("Runoff Efficiency by CN", **title_kw)
    ax2.legend(loc="lower right", framealpha=0.2, facecolor=PANEL,
               edgecolor=GRID, labelcolor=TEXT)
    ax2.yaxis.set_major_formatter(ticker.PercentFormatter())
    ax2.set_xlim(0, 150); ax2.set_ylim(0, 107)
    style_ax(ax2)

    # ── Panel C: Bar chart — Q at fixed P=50 mm ─────────────────────────────
    ax3 = fig.add_subplot(gs[1, 0])
    Q50 = [calculate_runoff(50, CN) for CN in CN_list]
    bars = ax3.bar([str(c) for c in CN_list], Q50,
                   color=[CN_PALETTE[c] for c in CN_list],
                   edgecolor=DARK, linewidth=0.8, width=0.62)
    for bar, q in zip(bars, Q50):
        ax3.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.6,
                 f"{q:.1f}", ha="center", va="bottom",
                 fontsize=9, fontweight="bold", color=TEXT)
    ax3.axhline(50, color=ACCENT, linestyle="--", lw=1.5, label="Total P = 50 mm")
    ax3.legend(framealpha=0.2, facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT)
    ax3.set_xlabel("Curve Number (CN)", **label_kw)
    ax3.set_ylabel("Runoff Q (mm)", **label_kw)
    ax3.set_title("Runoff at Fixed Rainfall P = 50 mm", **title_kw)
    ax3.set_ylim(0, 60)
    style_ax(ax3)

    # ── Panel D: Marginal runoff — dQ/dP at P=50 ────────────────────────────
    ax4 = fig.add_subplot(gs[1, 1])
    P_vals = np.linspace(1, 150, 400)
    for CN in CN_list:
        Q    = calculate_runoff_vectorized(P_vals, CN)
        dQdP = np.gradient(Q, P_vals) * 100  # as %
        ax4.plot(P_vals, dQdP, color=CN_PALETTE[CN], linewidth=2.2, label=f"CN = {CN}")
    ax4.axhline(100, color="white", linestyle="--", lw=1.2, alpha=0.4,
                label="Max 100%")
    ax4.set_xlabel("Rainfall P (mm)", **label_kw)
    ax4.set_ylabel("Marginal Runoff dQ/dP (%)", **label_kw)
    ax4.set_title("Marginal Runoff Rate (How fast Q grows with P)", **title_kw)
    ax4.legend(loc="lower right", framealpha=0.2, facecolor=PANEL,
               edgecolor=GRID, labelcolor=TEXT)
    ax4.yaxis.set_major_formatter(ticker.PercentFormatter())
    ax4.set_xlim(0, 150); ax4.set_ylim(0, 108)
    style_ax(ax4)

    plt.savefig(f"{OUT}/runoff_comparison.png", bbox_inches="tight",
                facecolor=DARK, dpi=160)
    print("✅  Saved: runoff_comparison.png")
    plt.close()


# ════════════════════════════════════════════════════════════════════════════
# PLOT 2 — AMC Comparison
# ════════════════════════════════════════════════════════════════════════════
def plot_amc_comparison():
    CN_II   = 80
    P_range = np.linspace(0, 150, 500)
    amcs    = ["AMC-I", "AMC-II", "AMC-III"]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    fig.suptitle(f"Antecedent Moisture Condition (AMC) Effect on Runoff  |  CN (AMC-II) = {CN_II}",
                 fontsize=14, fontweight="bold")

    # Left: Q vs P for three AMC classes
    ax1 = axes[0]
    for amc in amcs:
        CN_adj = adjust_cn_for_amc(CN_II, amc)
        Q_arr  = calculate_runoff_vectorized(P_range, CN_adj)
        ax1.plot(P_range, Q_arr, color=AMC_PALETTE[amc], linewidth=2.5,
                 label=f"{amc}  (CN = {CN_adj:.1f})")
        ax1.fill_between(P_range, Q_arr, alpha=0.07, color=AMC_PALETTE[amc])
    ax1.plot(P_range, P_range, "k--", lw=1.2, alpha=0.4, label="Q = P (max)")
    ax1.set_xlabel("Rainfall P (mm)"); ax1.set_ylabel("Runoff Q (mm)")
    ax1.set_title("Runoff Depth vs Rainfall for AMC Classes")
    ax1.legend(framealpha=0.9); ax1.grid(True, linestyle="--")
    ax1.set_xlim(0, 150); ax1.set_ylim(0, 155)

    # Right: Bar chart at representative rainfall values
    ax2    = axes[1]
    P_test = [25, 50, 75, 100]
    x      = np.arange(len(P_test))
    width  = 0.25

    for i, amc in enumerate(amcs):
        CN_adj = adjust_cn_for_amc(CN_II, amc)
        Q_bars = [calculate_runoff(P, CN_adj) for P in P_test]
        bars   = ax2.bar(x + (i - 1) * width, Q_bars, width,
                         label=f"{amc} (CN={CN_adj:.0f})",
                         color=AMC_PALETTE[amc], edgecolor="white", linewidth=0.6)
        for bar, q in zip(bars, Q_bars):
            if q > 1:
                ax2.text(bar.get_x() + bar.get_width() / 2,
                         bar.get_height() + 0.5,
                         f"{q:.0f}", ha="center", va="bottom", fontsize=8)

    ax2.set_xlabel("Rainfall Depth P (mm)")
    ax2.set_ylabel("Runoff Depth Q (mm)")
    ax2.set_title("Runoff by AMC Class at Key Rainfall Depths")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{p} mm" for p in P_test])
    ax2.legend(framealpha=0.9); ax2.grid(axis="y", linestyle="--")

    # Annotation: Physical meaning of AMC classes
    ax2.text(0.99, 0.02,
             "AMC-I:  Dry (low runoff potential)\n"
             "AMC-II: Normal (standard SCS-CN)\n"
             "AMC-III: Wet (high runoff potential)",
             transform=ax2.transAxes, ha="right", va="bottom",
             fontsize=8.5, style="italic",
             bbox=dict(boxstyle="round,pad=0.4", fc="lightyellow", ec="gray", alpha=0.9))

    plt.tight_layout()
    plt.savefig(f"{OUT}/amc_comparison.png", bbox_inches="tight", dpi=160)
    print("✅  Saved: amc_comparison.png")
    plt.close()


# ════════════════════════════════════════════════════════════════════════════
# PLOT 3 — Time-Area Watershed Routing
# ════════════════════════════════════════════════════════════════════════════
def plot_watershed_routing():
    # Synthetic design storm (mm per hour, 12-hour event)
    rainfall = np.array([0, 2, 5, 12, 30, 45, 35, 18, 8, 4, 2, 1], dtype=float)
    time_hr  = np.arange(len(rainfall))
    ta_curve = generate_synthetic_time_area(n_zones=6, shape="bell")

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Time-Area Watershed Routing — SCS-CN Runoff Hydrograph",
                 fontsize=14, fontweight="bold")

    # ── Panel A: Time-Area histogram ─────────────────────────────────────────
    ax1 = axes[0, 0]
    zones = [f"Zone {i+1}" for i in range(len(ta_curve))]
    ax1.bar(zones, ta_curve * 100, color="#3498db", edgecolor="white", linewidth=0.7)
    ax1.set_ylabel("Fractional Watershed Area (%)")
    ax1.set_title("Time-Area Histogram (Isochrone Zones)")
    ax1.set_ylim(0, max(ta_curve * 100) * 1.25)
    ax1.grid(axis="y", linestyle="--")
    for i, v in enumerate(ta_curve):
        ax1.text(i, v * 100 + 0.3, f"{v*100:.1f}%", ha="center", va="bottom", fontsize=9)

    # ── Panel B: Rainfall hyetograph ─────────────────────────────────────────
    ax2 = axes[0, 1]
    ax2.bar(time_hr, rainfall, color="#2ecc71", edgecolor="white", linewidth=0.5,
            width=0.8, label="Rainfall")
    ax2.set_xlabel("Time (hr)"); ax2.set_ylabel("Rainfall (mm/hr)")
    ax2.set_title("Design Storm Hyetograph")
    ax2.grid(axis="y", linestyle="--")
    ax2.set_xlim(-0.5, len(rainfall) - 0.5)

    # ── Panel C: Routed hydrographs for different CN ─────────────────────────
    ax3 = axes[1, 0]
    CN_routing = [60, 75, 80, 90]
    colors_r   = ["#27ae60", "#f39c12", "#e67e22", "#e74c3c"]
    for CN, col in zip(CN_routing, colors_r):
        res = time_area_routing(rainfall, CN=CN, time_area_curve=ta_curve,
                                dt_hr=1.0, watershed_area_km2=10.0)
        t   = res["time_hr"]
        Q   = res["discharge_m3s"]
        ax3.plot(t, Q, color=col, linewidth=2.2, label=f"CN = {CN}")
        pk  = Q.max()
        tpk = t[Q.argmax()]
        ax3.annotate(f"{pk:.2f}", xy=(tpk, pk), xytext=(tpk + 0.5, pk + 0.02),
                     fontsize=8, color=col)
    ax3.set_xlabel("Time (hr)"); ax3.set_ylabel("Discharge (m³/s)")
    ax3.set_title("Routed Hydrographs by CN Value")
    ax3.legend(framealpha=0.9); ax3.grid(True, linestyle="--")

    # ── Panel D: AMC effect on hydrograph ────────────────────────────────────
    ax4 = axes[1, 1]
    for amc, col in AMC_PALETTE.items():
        CN_adj = adjust_cn_for_amc(80, amc)
        res    = time_area_routing(rainfall, CN=CN_adj, time_area_curve=ta_curve,
                                   dt_hr=1.0, watershed_area_km2=10.0)
        t, Q   = res["time_hr"], res["discharge_m3s"]
        ax4.plot(t, Q, color=col, linewidth=2.2,
                 label=f"{amc}  (CN={CN_adj:.0f})")
        ax4.fill_between(t, Q, alpha=0.08, color=col)
    ax4.set_xlabel("Time (hr)"); ax4.set_ylabel("Discharge (m³/s)")
    ax4.set_title("Hydrograph Sensitivity to AMC (CN_II = 80)")
    ax4.legend(framealpha=0.9); ax4.grid(True, linestyle="--")

    plt.tight_layout()
    plt.savefig(f"{OUT}/watershed_routing.png", bbox_inches="tight", dpi=160)
    print("✅  Saved: watershed_routing.png")
    plt.close()


# ════════════════════════════════════════════════════════════════════════════
# PLOT 4 — SCS-CN vs Rational Method Comparison
# ════════════════════════════════════════════════════════════════════════════
def plot_method_comparison():
    P_range = np.linspace(0, 150, 500)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8))
    fig.suptitle("Runoff Method Comparison: SCS-CN vs Rational Method",
                 fontsize=14, fontweight="bold")

    mapping = [(60, 0.10, "Woods (good)"),
               (70, 0.25, "Pasture (fair)"),
               (80, 0.40, "Cultivated"),
               (90, 0.55, "Urban res."),
               (95, 0.75, "Urban comm."),
               (100,0.90, "Paved")]

    # ── Left: Q vs P comparison ──────────────────────────────────────────────
    ax1 = axes[0]
    for CN, C, label in mapping:
        Q_scs = calculate_runoff_vectorized(P_range, CN)
        Q_rat = C * P_range
        col   = CN_PALETTE[CN]
        ax1.plot(P_range, Q_scs, color=col, linewidth=2.2,
                 label=f"SCS CN={CN}")
        ax1.plot(P_range, Q_rat, color=col, linewidth=1.4,
                 linestyle=":", alpha=0.75)

    # Legend proxies
    from matplotlib.lines import Line2D
    proxy = [Line2D([0], [0], color="gray", lw=2.2, label="SCS-CN (solid)"),
             Line2D([0], [0], color="gray", lw=1.4, ls=":", label="Rational (dotted)")]
    handles, _ = ax1.get_legend_handles_labels()
    ax1.legend(handles=handles + proxy, loc="upper left", framealpha=0.9,
               ncol=2, fontsize=8.5)
    ax1.set_xlabel("Rainfall P (mm)"); ax1.set_ylabel("Runoff Q (mm)")
    ax1.set_title("Runoff Depth: SCS-CN vs Rational Method")
    ax1.grid(True, linestyle="--")
    ax1.set_xlim(0, 150); ax1.set_ylim(0, 155)

    # ── Right: Difference plot (SCS - Rational) ──────────────────────────────
    ax2 = axes[1]
    for CN, C, label in mapping:
        Q_scs  = calculate_runoff_vectorized(P_range, CN)
        Q_rat  = C * P_range
        diff   = Q_scs - Q_rat
        col    = CN_PALETTE[CN]
        ax2.plot(P_range, diff, color=col, linewidth=2.2,
                 label=f"CN={CN}, C={C}")

    ax2.axhline(0, color="black", lw=1.2, linestyle="--", alpha=0.6)
    ax2.fill_between(P_range, 0, alpha=0.05, color="red")
    ax2.set_xlabel("Rainfall P (mm)")
    ax2.set_ylabel("Difference: Q_SCS − Q_Rational (mm)")
    ax2.set_title("SCS-CN minus Rational Method")
    ax2.legend(framealpha=0.9, fontsize=8.5); ax2.grid(True, linestyle="--")
    ax2.set_xlim(0, 150)

    # Key observation annotation
    ax2.text(0.01, 0.96,
             "Positive → SCS-CN predicts MORE runoff\n"
             "Negative → Rational predicts MORE runoff\n"
             "Rational is linear; SCS-CN has a threshold",
             transform=ax2.transAxes, va="top", fontsize=8.5, style="italic",
             bbox=dict(boxstyle="round,pad=0.4", fc="lightyellow", ec="gray", alpha=0.9))

    plt.tight_layout()
    plt.savefig(f"{OUT}/method_comparison.png", bbox_inches="tight", dpi=160)
    print("✅  Saved: method_comparison.png")
    plt.close()


# ── Run all ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\nGenerating all plots …\n")
    plot_runoff_comparison()
    plot_amc_comparison()
    plot_watershed_routing()
    plot_method_comparison()
    print("\nAll plots generated successfully ✅")
