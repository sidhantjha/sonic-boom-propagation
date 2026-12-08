"""Report figures for the constrained LM1021 design study."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config
from studies.grid_resolution import BULK, PLANES
from studies.optimization import GAINS, SPACING, SEARCH_GRIDS, VERIFY_GRIDS


METRIC_NAMES = ("Positive peak", "Negative magnitude", "Peak-to-peak", "Squared integral")
UNITS = ("Pa", "Pa", "Pa", "Pa²·s")
COLORS = ("#176583", "#b65429", "#427853", "#73529b")


def draw_figures(tables, arrays, summary, folder):
    plt.rcParams.update({"font.size": 10, "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.2})

    def save(fig, name):
        for ext in ("png", "pdf"):
            fig.savefig(folder / f"phase5_{name}.{ext}", dpi=180)
        plt.close(fig)

    winner = summary["winner"]
    designs = {r["design"]: r for r in tables["designs"]}
    screen = SEARCH_GRIDS[-1]
    sensitivity = tables["sensitivity"]
    original = [r for r in sensitivity if r["family"] == "Original" and r["nodes"] == screen]
    baseline = original[-1]
    source = tables["source_knots"]

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6), sharey=True, layout="constrained")
    for family, parameter, axis in zip(("Compression", "Expansion", "Spacing"),
                                       ("compression", "expansion", "spacing"), axes):
        for index, label in [("D00", "Original"), *[
            (r["design"], f"{designs[r['design']][parameter]:+g}")
            for r in sensitivity if r["family"] == family and r["sigma"] == 0
        ]]:
            points = [r for r in source if r["design"] == index]
            axis.plot([r["retarded_time_s"] for r in points], [r["pressure_pa"] for r in points],
                      label=label, color="0.3" if index == "D00" else None)
        axis.set(title=family, xlabel="Retarded time (s)", xlim=(-0.035, 0.52))
        axis.legend()
    axes[0].set_ylabel("Initial perturbation (Pa)")
    save(fig, "waveform_families")

    fig, axes = plt.subplots(2, 3, figsize=(12, 6.4), layout="constrained")
    cases = (("Compression", "compression", "Compression gain"),
             ("Expansion", "expansion", "Expansion gain"), ("Spacing", "spacing", "Spacing change r"),
             ("Viscosity", "viscosity", "Effective viscosity ν"))
    for (family, parameter, label), axis in zip(cases, axes.flat):
        rows = [baseline, *[r for r in sensitivity
                            if r["family"] == family and r["sigma"] == 1 and r["nodes"] == screen]]
        positions = [r["viscosity"] if parameter == "viscosity"
                     else designs[r["design"]][parameter] for r in rows]
        order = np.argsort(positions)
        for key, color in zip(BULK, COLORS):
            values = [100*(r[key]/baseline[key]-1) for r in rows]
            axis.plot(np.asarray(positions)[order], np.asarray(values)[order], "o-", color=color)
        axis.axhline(0, color="0.5", lw=0.7)
        axis.set(xlabel=label, ylabel="Change at σ = 1 (%)")
        if parameter == "viscosity":
            axis.set_xticks(positions, [f"{x:g}" for x in positions])
    axis = axes.flat[4]
    for key, color, label in zip(BULK, COLORS, METRIC_NAMES):
        axis.plot([r["distance_m"]/1000 for r in original],
                  [100*(r[key]/original[0][key]-1) for r in original], "o-", color=color, label=label)
    axis.set(xlabel="Model path (km)", ylabel="Original change from source (%)")
    handles, labels = axis.get_legend_handles_labels()
    axes.flat[5].axis("off")
    axes.flat[5].legend(handles, labels, loc="center", frameon=False)
    fig.suptitle("One-factor screening on 16,385 nodes")
    save(fig, "sensitivity")

    reference = SEARCH_GRIDS[1]
    objective_column = f"objective_{reference}"
    valid = [r[objective_column] for r in designs.values() if r["feasible"]]
    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.7), sharey=True, layout="constrained")
    half = (GAINS[1]-GAINS[0])/2
    for spacing, axis in zip(SPACING, axes):
        matrix = np.full((len(GAINS), len(GAINS)), np.nan)
        for row in designs.values():
            if row["spacing"] == spacing and row["feasible"]:
                matrix[GAINS.index(row["expansion"]), GAINS.index(row["compression"])] = row[objective_column]
        axis.set_facecolor("#e3e6e9")
        picture = axis.imshow(matrix, origin="lower", extent=[GAINS[0]-half, GAINS[-1]+half]*2,
                              cmap="viridis_r", vmin=min(valid), vmax=max(valid))
        for design in summary["finalists"]:
            row = designs[design]
            if row["spacing"] == spacing:
                axis.scatter(row["compression"], row["expansion"], s=94,
                             marker="*" if design == winner else "o", facecolors="none",
                             edgecolors="white", linewidths=1.5)
        axis.set(title=f"Spacing r = {spacing:g}", xlabel="Compression gain",
                 xticks=GAINS, yticks=GAINS)
        axis.grid(False)
    axes[0].set_ylabel("Expansion gain")
    fig.colorbar(picture, ax=axes, label="Final peak-to-peak (Pa)", shrink=0.85)
    fig.suptitle(f"{reference:,}-node search · Gray is infeasible, star marks the selected design")
    save(fig, "optimization_landscape")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.9), layout="constrained")
    order = sorted((r for r in designs.values() if r["feasible"]), key=lambda r: r["search_order"])
    values = [r[objective_column] for r in order]
    axes[0].plot(range(1, len(values)+1), values, ".", color="#9ab4bf", label="Feasible design")
    axes[0].step(range(1, len(values)+1), np.minimum.accumulate(values), where="post",
                 color=COLORS[0], label="Best so far")
    axes[0].set(xlabel="Design evaluation order", ylabel="Final peak-to-peak (Pa)",
                title=f"Search on {reference:,} nodes")
    axes[0].legend()
    propagation = [r for r in tables["propagation"]
                   if r["sigma"] == 1 and r["viscosity"] == config.VISCOSITY]
    all_grids = (*SEARCH_GRIDS, *VERIFY_GRIDS)
    for design in ["D00", *summary["finalists"]]:
        values = {r["nodes"]: r["peak_to_peak_pa"] for r in propagation if r["design"] == design}
        label = "Original" if design == "D00" else design
        axes[1].plot(range(len(all_grids)), [values[n] for n in all_grids], "o-", label=label)
    axes[1].set(xticks=range(len(all_grids)), xticklabels=[f"{(n-1)//1024}k+1" for n in all_grids],
                xlabel="Grid nodes", ylabel="Final peak-to-peak (Pa)", title="Finalist ranking by grid")
    axes[1].legend()
    save(fig, "optimization_history")

    n = VERIFY_GRIDS[-1]
    tau = arrays[f"tau_{n}"]
    original_pressure = arrays[f"pressure_D00_{n}"]
    optimized_pressure = arrays[f"pressure_{winner}_{n}"]
    active = np.maximum(np.abs(original_pressure), np.abs(optimized_pressure)).max(axis=0) > 0.05
    xlim = tau[active][[0, -1]] + np.array([-0.017, 0.017])
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True, sharey=True, layout="constrained")
    for index, (axis, sigma) in enumerate(zip(axes.flat, PLANES)):
        axis.plot(tau, original_pressure[index], color=COLORS[0], label="Original")
        axis.plot(tau, optimized_pressure[index], color=COLORS[1], ls="--", label=winner)
        axis.set(title=f"σ = {sigma:g}", xlim=xlim)
        axis.axhline(0, color="0.55", lw=0.6)
    axes[0, 1].legend()
    for axis in axes[:, 0]:
        axis.set_ylabel("Pressure perturbation (Pa)")
    for axis in axes[1]:
        axis.set_xlabel("Retarded time (s)")
    save(fig, "optimized_propagation")

    final = [r for r in tables["verification"] if r["sigma"] == 1]
    winner_rows = {r["metric"]: r for r in final if r["design"] == winner}
    fig, axes = plt.subplots(2, 2, figsize=(8.5, 6), layout="constrained")
    for metric, label, unit, axis in zip(BULK, METRIC_NAMES, UNITS, axes.flat):
        row = winner_rows[metric]
        bars = axis.bar(["Original", winner], [row["baseline_fine"], row["candidate_fine"]],
                        color=COLORS[:2], width=0.65)
        axis.bar_label(bars, fmt="%.2f", padding=2)
        direction = "reduction" if row["reduction_pct"] >= 0 else "increase"
        axis.set(title=f"{label} · {abs(row['reduction_pct']):.2f}% {direction}", ylabel=unit,
                 ylim=(0, 1.19*max(row["baseline_fine"], row["candidate_fine"])))
    fig.suptitle("Final plane on 65,537 nodes")
    save(fig, "metric_comparison")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.1), layout="constrained")
    short = ("Positive", "Negative", "Peak-to-peak", "Squared integral")
    for i, design in enumerate(summary["finalists"]):
        rows = [r for r in tables["verification"] if r["design"] == design and r["sigma"] > 0]
        xpos = np.arange(len(BULK)) + (i-0.5)*0.23
        gaps = [100*max(r["grid_gap"] for r in rows if r["metric"] == key) for key in BULK]
        last = {r["metric"]: r for r in rows if r["sigma"] == 1}
        axes[0].scatter(xpos, gaps, color=COLORS[i], label=design, s=38)
        axes[1].errorbar(xpos, [last[k]["reduction_pct"] for k in BULK],
                         yerr=[last[k]["uncertainty_pct"] for k in BULK],
                         fmt="o", capsize=4, color=COLORS[i], label=design)
    axes[0].axhline(1, color="0.4", ls="--", label="1% target")
    axes[1].axhline(0, color="0.4", ls="--")
    axes[0].set(title="32,769 → 65,537 nodes", ylabel="Maximum bulk change (%)")
    axes[1].set(title="Final reduction with grid-difference allowance", ylabel="Reduction (%)")
    for axis in axes:
        axis.set(xticks=range(len(BULK)), xticklabels=short)
        axis.legend()
    save(fig, "optimization_verification")
