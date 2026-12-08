"""Figures for the Phase 3 numerical verification report."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
import numpy as np

from studies.convergence import slopes
from studies.grid_resolution import BULK_LIMIT, FRONT_LIMIT


FIGURE_NAMES = (
    "analytical_verification", "spatial_convergence", "temporal_convergence",
    "grid_independence", "shock_resolution", "numerical_dissipation", "boundary_independence",
)


def phase3_figures(tables, folder):
    plt.rcParams.update({"font.size": 10, "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False})

    def save(fig, name):
        for extension in ("png", "pdf"):
            fig.savefig(folder / f"phase3_{name}.{extension}", dpi=200)
        plt.close(fig)

    data = tables["analytical_profiles"]
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.5), sharex="col", layout="constrained")
    for column, case in enumerate(("Cole-Hopf", "Traveling shock")):
        rows = [row for row in data if row["case"] == case]
        x = [row["xi"] for row in rows]
        axes[0, column].plot(x, [row["exact"] for row in rows], color="0.25", label="Exact")
        axes[0, column].plot(x, [row["numerical"] for row in rows], "--", label="Numerical")
        axes[0, column].set(title=case, ylabel="Amplitude u")
        axes[0, column].legend()
        axes[1, column].plot(x, [row["error"] for row in rows], color="C1")
        axes[1, column].set(xlabel="Waveform coordinate ξ", ylabel="Numerical − exact")
        axes[1, column].axhline(0, color="0.6", linewidth=0.8)
    save(fig, "analytical_verification")

    for name, scale, expected, xlabel, groups in (
        ("spatial_convergence", "h", 1, "Grid spacing h", ("Cole-Hopf", "Traveling shock")),
        ("temporal_convergence", "k", 2, "Propagation step k", ("Fixed-grid reference",)),
    ):
        fig, axes = plt.subplots(1, len(groups), figsize=(4.8*len(groups), 3.7),
                                 squeeze=False, layout="constrained")
        for case, axis in zip(groups, axes[0]):
            rows = tables[name]
            if scale == "h":
                rows = [row for row in rows if row["case"] == case]
            x = np.array([row[scale] for row in rows])
            orders = slopes(rows, scale)
            for norm, label in (("l1", "L¹"), ("l2", "L²"), ("linf", "L∞")):
                axis.loglog(x, [row[norm] for row in rows], "o-", label=f"{label} ({orders[norm]:.2f})")
            axis.loglog(x, rows[0]["l2"]*(x/x[0])**expected, "--", color="0.4",
                        label=f"Order {expected}")
            axis.set(title=case, xlabel=xlabel, ylabel="Absolute error")
            if scale == "k":
                axis.set_xticks(x, [f"1/{round(1/k)}" for k in x])
                axis.xaxis.set_minor_formatter(NullFormatter())
            axis.grid(alpha=0.2, which="both")
            axis.legend(title="Norm (fitted slope)")
        save(fig, name)

    grid_rows = tables["grid_resolution"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), layout="constrained")
    for axis, case in zip(axes, ("Baseline", "Low viscosity")):
        for sigma in (0.25, 0.5, 1):
            rows = [r for r in grid_rows if r["case"] == case and r["sigma"] == sigma
                    and r["successive_bulk_change"] != ""]
            axis.loglog([r["nodes"] for r in rows], [100*r["successive_bulk_change"] for r in rows],
                        "o-", label=f"σ = {sigma:g}")
        axis.axhline(100*BULK_LIMIT, color="0.4", linestyle="--", label="1% target")
        axis.set(title=case, xlabel="Fine grid nodes", ylabel="Largest bulk metric change (%)")
        nodes = sorted({int(r["nodes"]) for r in grid_rows if r["case"] == case})[1:]
        axis.set_xticks(nodes, [f"{(n-1)//1024}k+1" for n in nodes])
        axis.xaxis.set_minor_formatter(NullFormatter())
        axis.grid(alpha=0.2, which="both")
        axis.legend()
    save(fig, "grid_independence")

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), layout="constrained")
    for case in ("Baseline", "Low viscosity"):
        rows = [r for r in grid_rows if r["case"] == case and r["sigma"] == 1]
        nodes = [r["nodes"] for r in rows]
        axes[0].semilogx(nodes, [r["max_gradient_pa_per_s"]/1000 for r in rows], "o-", label=case)
        axes[1].semilogx(nodes, [1000*r["front_width_s"] for r in rows], "o-", label=case)
        axes[2].loglog(nodes[1:], [100*r["successive_front_change"] for r in rows[1:]], "o-", label=case)
    axes[2].axhline(100*FRONT_LIMIT, color="0.4", linestyle="--", label="5% target")
    for axis, label in zip(axes, ("Maximum |dp/dτ| (kPa/s)", "Equivalent front width (ms)",
                                "Largest gradient/width change (%)")):
        axis.set(xlabel="Grid nodes", ylabel=label)
        shown_nodes = nodes[1:] if axis is axes[2] else nodes
        axis.set_xticks(shown_nodes, [f"{(int(n)-1)//1024}k+1" for n in shown_nodes])
        axis.xaxis.set_minor_formatter(NullFormatter())
        axis.grid(alpha=0.2, which="both")
    axes[2].legend()
    fig.suptitle("LM1021 front resolution at σ = 1")
    save(fig, "shock_resolution")

    fig, axis = plt.subplots(figsize=(6.7, 4), layout="constrained")
    for index, case in enumerate(("Baseline", "Low viscosity")):
        rows = [r for r in grid_rows if r["case"] == case and r["sigma"] == 1]
        nodes = [r["nodes"] for r in rows]
        axis.loglog(nodes, [r["viscosity_ratio_initial"] for r in rows], "o-", color=f"C{index}",
                    label=f"{case}, initial")
        axis.loglog(nodes, [r["viscosity_ratio_plane"] for r in rows], "s--", color=f"C{index}",
                    label=f"{case}, σ = 1")
    axis.axhline(1, color="0.4", linestyle=":")
    axis.set(xlabel="Grid nodes", ylabel="Estimated Rusanov viscosity / model viscosity")
    axis.grid(alpha=0.2, which="both")
    axis.legend()
    save(fig, "numerical_dissipation")

    fig, axes = plt.subplots(2, 2, figsize=(9, 5.5), sharex="col", layout="constrained")
    for column, case in enumerate(("Baseline", "Low viscosity")):
        rows = [row for row in tables["boundary_profiles"] if row["case"] == case]
        x = [r["xi"] for r in rows]
        axes[0, column].plot(x, [r["default_u"] for r in rows], label="Default domain")
        axes[0, column].plot(x, [r["enlarged_u"] for r in rows], "--", label="Enlarged domain")
        axes[0, column].set(title=case, ylabel="Amplitude u")
        axes[0, column].legend()
        axes[1, column].plot(x, [r["difference"] for r in rows], color="C1")
        axes[1, column].set(xlabel="Waveform coordinate ξ", ylabel="Default − enlarged")
    fig.suptitle("Boundary comparison at σ = 1 on shared nodes")
    save(fig, "boundary_independence")
