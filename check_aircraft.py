"""Generate or validate Phase 4 LM1021 propagation results."""

import argparse
import csv
import json
import platform

import numpy as np
import matplotlib

import config
from check_convergence import FIGURES, ROOT, TABLES, hashes, read_tables
from check_setup import check_integrity, save_figure
from src import model, waveforms
from studies.grid_resolution import BULK, BULK_LIMIT, FRONT, FRONT_LIMIT, PLANES, metrics
from studies.verification import timed_solve


MANIFEST = TABLES / "phase4_manifest.json"
METRICS = TABLES / "phase4_metrics.csv"
PROFILES = TABLES / "phase4_waveforms.npz"
WAVEFORM_FIGURE = FIGURES / "phase4_waveforms.png"
METRIC_FIGURE = FIGURES / "phase4_bulk_metrics.png"
OUTPUTS = (METRICS, PROFILES, WAVEFORM_FIGURE, METRIC_FIGURE,
           WAVEFORM_FIGURE.with_suffix(".pdf"), METRIC_FIGURE.with_suffix(".pdf"))
GRIDS = (32769, 65537)


def input_files():
    names = (
        "check_aircraft.py", "check_convergence.py", "check_setup.py", "config.py", "src/model.py", "src/solver.py",
        "src/waveforms.py", "studies/grid_resolution.py", "studies/verification.py",
        "data/sources.json", "data/raw/lm1021_dpp.plt", "data/raw/standard_atmo.txt",
        "results/tables/phase3_grid_resolution.csv",
    )
    return [ROOT / name for name in names]


def propagate(samples, atmosphere, scales, origin, nodes):
    raw_x, ratio = samples.T
    xi, u, _ = model.nondimensionalize(
        model.axial_to_retarded_time(raw_x, origin, scales["aircraft_speed_m_s"]),
        model.pressure_from_ratio(ratio, atmosphere["pressure_pa"]), 0, scales,
    )
    grid = model.uniform_grid(nodes - 1)
    initial = model.initial_condition(grid, xi, u)
    locations, states, stats = timed_solve(
        initial, grid, config.VISCOSITY, config.MAX_PROPAGATION, output_locations=PLANES,
    )
    if not np.array_equal(locations, PLANES):
        raise ValueError("Unexpected propagation planes")
    return grid, states, stats


def draw_figures(rolls, retarded_time, pressure, rows):
    import matplotlib.pyplot as plt

    unique_rolls = (0, 30)
    labels = ("0°", "±30°")
    fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True, layout="constrained")
    for roll, label, axis in zip(unique_rolls, labels, axes):
        for sigma, values in zip(PLANES, pressure[rolls.index(roll)]):
            axis.plot(retarded_time, values, label=f"σ = {sigma:g}")
        axis.set(title=f"Roll {label}", ylabel="Pressure perturbation (Pa)")
        axis.axhline(0, color="0.5", linewidth=0.6)
        axis.grid(alpha=0.2)
    axes[0].legend(ncols=2, loc="upper right")
    axes[-1].set_xlabel("Retarded time (s)")
    save_figure(plt, fig, WAVEFORM_FIGURE.name)

    fig, axes = plt.subplots(2, 2, figsize=(8, 6), layout="constrained")
    for key, ylabel, axis in zip(BULK, ("Peak overpressure (Pa)", "Negative pressure magnitude (Pa)",
                                      "Peak-to-peak pressure (Pa)", "Squared integral (Pa²·s)"),
                                 axes.flat):
        for roll, label in zip(unique_rolls, labels):
            subset = [r for r in rows if r["roll_deg"] == roll]
            axis.plot([r["distance_m"]/1000 for r in subset], [r[key] for r in subset],
                      "o-", label=label)
        axis.set(xlabel="Model propagation distance (km)", ylabel=ylabel)
        axis.grid(alpha=0.2)
    axes[0, 0].legend(title="Roll")
    save_figure(plt, fig, METRIC_FIGURE.name)


def run(phase3):
    inputs = hashes(input_files())
    signatures, metadata = waveforms.load_pressure_signatures()
    atmosphere = model.reference_atmosphere(metadata["cruise_altitude_m"])
    scales = model.reference_scales(atmosphere, metadata)
    rolls = config.ROLL_ANGLES_DEG
    origin = signatures[0][0, 0]
    results = {}
    for roll in (0, 30, -30):
        if roll == -30 and np.array_equal(signatures[-30], signatures[30]):
            print("The ±30° source knots are identical. Reusing propagation.", flush=True)
            results[roll] = results[30]
            continue
        print(f"Running roll {roll:+d}° at {GRIDS[1]:,} nodes.", flush=True)
        grid, states, stats = propagate(signatures[roll], atmosphere, scales, origin, GRIDS[1])
        if roll == metadata["undertrack_roll_deg"]:
            coarse = [r for r in phase3["grid_resolution"]
                      if r["case"] == "Baseline" and r["nodes"] == GRIDS[0]
                      and r["viscosity"] == config.VISCOSITY]
            if [r["sigma"] for r in coarse] != list(PLANES):
                raise ValueError("Missing matching Phase 3 baseline planes")
        else:
            print(f"Running roll {roll:+d}° at {GRIDS[0]:,} nodes.", flush=True)
            coarse_grid, coarse_states, _ = propagate(
                signatures[roll], atmosphere, scales, origin, GRIDS[0],
            )
            coarse = [metrics(coarse_grid, values, scales) for values in coarse_states]
        results[roll] = (grid, states, stats, coarse)

    rows = []
    edge = (grid < grid[0] + 0.5) | (grid > grid[-1] - 0.5)
    for roll in rolls:
        grid, states, stats, coarse = results[roll]
        for sigma, u, old in zip(PLANES, states, coarse):
            fine = metrics(grid, u, scales)
            changes = {f"change_{key}": abs(old[key]/fine[key] - 1) for key in (*BULK, *FRONT)}
            rows.append(dict(roll_deg=roll, sigma=sigma, distance_m=sigma*scales["distance_m"],
                             viscosity=config.VISCOSITY, coarse_nodes=GRIDS[0], nodes=grid.size,
                             **fine, **{f"coarse_{key}": old[key] for key in (*BULK, *FRONT)},
                             **changes, edge_relative_amplitude=np.max(np.abs(u[edge]))/
                             np.max(np.abs(u)), **stats))

    xi_time = grid * scales["time_s"]
    pressures = np.stack([results[roll][1] for roll in rolls]) * scales["pressure_pa"]
    np.savez_compressed(PROFILES, roll_deg=rolls, sigma=PLANES,
                        distance_m=np.asarray(PLANES)*scales["distance_m"], xi=grid,
                        retarded_time_s=xi_time, pressure_pa=pressures)
    with METRICS.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    draw_figures(rolls, xi_time, pressures, rows)
    if inputs != hashes(input_files()):
        raise ValueError("Phase 4 inputs changed during generation")
    manifest = dict(python=platform.python_version(), numpy=np.__version__,
                    matplotlib=matplotlib.__version__, inputs=inputs, outputs=hashes(OUTPUTS))
    temporary = MANIFEST.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)


def validate():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["inputs"] != hashes(input_files()):
        raise ValueError("Phase 4 inputs changed. Run python check_aircraft.py --full.")
    if manifest["outputs"] != hashes(OUTPUTS):
        raise ValueError("A Phase 4 artifact has changed")
    with METRICS.open(newline="", encoding="utf-8") as stream:
        rows = [{key: float(value) for key, value in row.items()} for row in csv.DictReader(stream)]
    if ([(r["roll_deg"], r["sigma"]) for r in rows] !=
            [(roll, sigma) for roll in config.ROLL_ANGLES_DEG for sigma in PLANES]
            or not all(np.isfinite(list(r.values())).all() for r in rows)):
        raise ValueError("Unexpected roll/plane coverage or nonfinite metrics")
    with np.load(PROFILES) as data:
        if (data["pressure_pa"].shape != (len(config.ROLL_ANGLES_DEG), len(PLANES), GRIDS[1])
                or not np.array_equal(data["roll_deg"], config.ROLL_ANGLES_DEG)
                or not np.array_equal(data["sigma"], PLANES)
                or not np.isfinite(data["pressure_pa"]).all()):
            raise ValueError("Invalid saved waveforms")
    if max(r["edge_relative_amplitude"] for r in rows) >= config.BOUNDARY_ERROR_LIMIT:
        raise ValueError("Boundary padding amplitude exceeds its tolerance")
    if not all(0 < r["max_stability"] <= config.STEP_SAFETY + config.ROUND_OFF_TOLERANCE for r in rows):
        raise ValueError("Propagation stability limit exceeded")
    for roll in config.ROLL_ANGLES_DEG:
        propagated = [r for r in rows if r["roll_deg"] == roll and r["sigma"] > 0]
        bulk = max(r[f"change_{key}"] for r in propagated for key in BULK)
        front = max(r[f"change_{key}"] for r in propagated for key in FRONT)
        print(f"Roll {roll:+d}°: bulk {bulk:.3%}, front {front:.3%} "
              f"({'qualified' if front < FRONT_LIMIT else 'unresolved'})")
        if bulk >= BULK_LIMIT:
            raise ValueError(f"Roll {roll:+d}° bulk metrics exceed the grid-change limit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="recompute Phase 4 artifacts")
    args = parser.parse_args()
    try:
        check_integrity()
        phase3 = read_tables()
        if args.full:
            run(phase3)
        validate()
    except (OSError, ValueError, KeyError, FloatingPointError) as error:
        print(f"FAIL Phase 4 validation: {error}")
        return 1
    print("Phase 4 bulk qualification and artifact checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
