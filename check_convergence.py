"""Run the Phase 3 studies or validate previously generated results."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter

import matplotlib
import numpy as np

import config
from check_setup import check_integrity
from studies.convergence import NORMS, slopes, spatial_study, temporal_study
from studies.grid_resolution import BULK_LIMIT, FRONT_LIMIT, aircraft_study
from studies.plots import FIGURE_NAMES, phase3_figures
from studies.verification import verify


ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
MANIFEST = TABLES / "phase3_manifest.json"
TABLE_NAMES = ("analytical_errors", "analytical_profiles", "spatial_convergence",
               "temporal_convergence", "temporal_references", "grid_resolution",
               "boundary_independence", "boundary_profiles")


def hashes(paths):
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}


def input_files():
    names = (
        "config.py", "check_convergence.py", "check_setup.py",
        "src/solver.py", "src/model.py", "src/waveforms.py",
        "studies/convergence.py", "studies/grid_resolution.py", "studies/plots.py",
        "studies/verification.py", "data/sources.json",
        "data/raw/lm1021_dpp.plt", "data/raw/standard_atmo.txt",
    )
    return [ROOT / name for name in names]


def output_files():
    return ([TABLES / f"phase3_{name}.csv" for name in TABLE_NAMES] +
            [FIGURES / f"phase3_{name}.{ext}" for name in FIGURE_NAMES for ext in ("png", "pdf")])


def run_full():
    start = perf_counter()
    inputs = hashes(input_files())
    print("Running exact-solution and convergence studies.", flush=True)
    analytical, profiles = verify()
    spatial = spatial_study()
    temporal, references = temporal_study()
    grid, boundary, boundary_profiles = aircraft_study()
    tables = dict(zip(TABLE_NAMES, (analytical, profiles, spatial, temporal, references,
                                   grid, boundary, boundary_profiles)))
    for name, rows in tables.items():
        with (TABLES / f"phase3_{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    phase3_figures(tables, FIGURES)
    manifest = dict(created_utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                    numpy=np.__version__, matplotlib=matplotlib.__version__, inputs=inputs,
                    outputs=hashes(output_files()), study_seconds=perf_counter()-start)
    temporary = MANIFEST.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)


def read_tables():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["inputs"] != hashes(input_files()):
        raise ValueError("Full-study results are stale. Run python check_convergence.py --full.")
    if manifest["outputs"] != hashes(output_files()):
        raise ValueError("A full-study figure or CSV has changed.")
    print(f"Full study generated {manifest['created_utc']} in {manifest['study_seconds']:.2f} s "
          f"(Python {manifest['python']}, NumPy {manifest['numpy']}).")
    tables = {}
    for name in TABLE_NAMES:
        with (TABLES / f"phase3_{name}.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if not rows:
            raise ValueError(f"Empty CSV: {name}")
        tables[name] = [{key: value if key == "case" or value == "" else float(value)
                         for key, value in row.items()} for row in rows]
        if not all(np.isfinite(value) for row in tables[name] for value in row.values()
                   if isinstance(value, float)):
            raise ValueError(f"Nonfinite CSV values: {name}")
    return tables


def evaluate(tables, quick):
    failures = []

    def report(number, name, passed, details, mandatory=True):
        print(f"{'PASS' if passed else 'FAIL'} {number:02d} {name}: {details}"
              f"{' (unresolved configuration)' if not passed and not mandatory else ''}")
        if not passed and mandatory:
            failures.append(number)

    analytical = tables["analytical_errors"]
    analytical_ok = all(max(r["relative_l2"], r["scaled_linf"]) <
                        (0.005 if r["case"] == "Cole-Hopf" else 0.01) for r in analytical)
    quick_ok = all(max(r["relative_l2"], r["scaled_linf"]) < 0.025 for r in quick)
    report(1, "Independent analytical verification", analytical_ok and quick_ok,
           ", ".join(f"{r['case']} relative L2={r['relative_l2']:.6g}" for r in analytical))

    spatial = tables["spatial_convergence"]
    spatial_ok = True
    details = []
    for case in ("Cole-Hopf", "Traveling shock"):
        rows = [r for r in spatial if r["case"] == case]
        orders = slopes(rows, "h")
        fraction = max(r["time_check_fraction"] for r in rows)
        spatial_ok &= len(rows) >= 5 and all(0.85 <= orders[n] <= 1.15 for n in NORMS) and fraction < 0.01
        details.append(f"{case} L2 slope={orders['l2']:.4f}, step sensitivity <={fraction:.3g}")
    report(2, "Spatial convergence", spatial_ok, "; ".join(details))

    temporal = tables["temporal_convergence"]
    orders = slopes(temporal, "k")
    fraction = max(r["reference_check_fraction"] for r in temporal)
    fixed = all(r["min_step"] == r["max_step"] == r["k"] and r["steps"] == r["sigma"]/r["k"]
                for r in temporal)
    report(3, "Temporal convergence", len(temporal) >= 5 and fixed and
           all(1.85 <= orders[n] <= 2.15 for n in NORMS) and fraction < 0.01
           and temporal[-1]["relative_l2"] > 1e-11,
           f"L2 slope={orders['l2']:.4f}, reference sensitivity <={fraction:.3g}")

    grid = tables["grid_resolution"]
    resolutions = {}
    for number, case in ((4, "Baseline"), (5, "Low viscosity")):
        nodes = max(r["nodes"] for r in grid if r["case"] == case)
        rows = [r for r in grid if r["case"] == case and r["nodes"] == nodes and r["sigma"] > 0]
        bulk = max(r["successive_bulk_change"] for r in rows)
        front = max(r["successive_front_change"] for r in rows)
        resolutions[case] = nodes, bulk < BULK_LIMIT
        passed = bulk < BULK_LIMIT and (number == 4 or front < FRONT_LIMIT)
        report(number, f"{case} grid resolution", passed,
               f"{nodes:,.0f} nodes, bulk {bulk:.3%}, front {front:.3%} "
               f"({'front qualified' if front < FRONT_LIMIT else 'front unresolved'})", mandatory=number == 4)

    ratios_ok = all(0 < r["viscosity_ratio_plane"] <= r["viscosity_ratio_initial"]*(1+1e-12)
                    and np.isclose(r["viscosity_ratio_initial"] / r["h"],
                                   next(g["viscosity_ratio_initial"] / g["h"] for g in grid
                                        if g["case"] == r["case"]), rtol=1e-12)
                    for r in grid)
    report(6, "Numerical dissipation assessment", ratios_ok,
           ", ".join(f"{case} finest initial ratio={next(r['viscosity_ratio_initial'] for r in grid if r['case'] == case and r['nodes'] == nodes):.3f}"
                     for case, (nodes, _) in resolutions.items()))

    boundary = tables["boundary_independence"]
    contamination = max(max(r["relative_linf"], r["bulk_change"], r["front_change"],
                            r["edge_relative_amplitude"]) for r in boundary)
    report(7, "Boundary independence", contamination < config.BOUNDARY_ERROR_LIMIT,
           f"largest normalized difference or edge amplitude={contamination:.6g}")
    stats = analytical + spatial + temporal + tables["temporal_references"] + grid + boundary + quick
    stability = max(max(r["max_stability"], r.get("time_check_stability", 0.0)) for r in stats)
    report(8, "Stability compliance", 0 < stability <= config.STEP_SAFETY + config.ROUND_OFF_TOLERANCE,
           f"maximum C+2r={stability:.15g}")
    report(9, "Figures and CSV integrity", True, f"{2*len(FIGURE_NAMES)} figures and {len(TABLE_NAMES)} CSVs verified")
    nodes, baseline_ok = resolutions["Baseline"]
    report(10, "Recommended final simulation resolution", baseline_ok,
           f"{nodes:,.0f} nodes for baseline bulk metrics; qualify each front-sensitive or optimized waveform")
    print(f"Mandatory failures: {len(failures)}. Low-viscosity qualification is reported separately.")
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="recompute all Phase 3 artifacts")
    args = parser.parse_args()
    try:
        check_integrity()
        quick, _ = verify(quick=True)
        if args.full:
            run_full()
        return evaluate(read_tables(), quick)
    except (OSError, ValueError, RuntimeError, KeyError, FloatingPointError) as error:
        print(f"FAIL Phase 3 validation: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
