"""Independently reconstruct the headline results and check output provenance."""

import csv
import json
import sys

import numpy as np

from check_aircraft import OUTPUTS as AIRCRAFT_OUTPUTS
from check_convergence import FIGURES, ROOT, TABLES, hashes, output_files as verification_outputs
from check_optimization import output_files as optimization_outputs
from studies.grid_resolution import BULK


SUMMARY = TABLES / "summary.csv"
MANIFEST = TABLES / "project_manifest.json"
DIAGNOSTICS = (
    "phase0_undertrack_signature", "phase0_roll_signatures", "phase0_atmospheric_profiles",
    "phase1_initial_condition", "phase1_nondimensional_waveform", "phase1_grid_resolution",
    "phase2_traveling_shock", "phase2_periodic_exact", "phase2_conservation",
)
UNITS = ("Pa", "Pa", "Pa", "Pa^2 s")


def generated_files():
    return [
        *[FIGURES / f"{name}.{ext}" for name in DIAGNOSTICS for ext in ("png", "pdf")],
        *verification_outputs(), *AIRCRAFT_OUTPUTS, *optimization_outputs(),
        *[TABLES / f"phase{n}_manifest.json" for n in (3, 4, 5)], SUMMARY,
    ]


def read(name):
    with (TABLES / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def pressure_metrics(time, pressure):
    # Two-point Gaussian quadrature integrates each squared linear segment exactly.
    left, right = pressure[:-1], pressure[1:]
    midpoint, offset = (left + right)/2, (right - left)/(2*np.sqrt(3))
    squared = np.dot(np.diff(time), ((midpoint-offset)**2 + (midpoint+offset)**2)/2)
    return [pressure.max(), -pressure.min(), np.ptp(pressure), squared]


def summary_rows():
    rows = []

    def add(case, metric, value, unit, source):
        rows.append(dict(case=case, metric=metric, value=float(value), unit=unit, source=source))

    for table, case, step, subset in (
        ("spatial_convergence", "Cole-Hopf", "h", "Cole-Hopf"),
        ("spatial_convergence", "Traveling shock", "h", "Traveling shock"),
        ("temporal_convergence", "SSPRK2", "k", None),
    ):
        source = f"phase3_{table}"
        points = [r for r in read(source) if subset is None or r["case"] == subset][-4:]
        x, y = (np.log([float(r[k]) for r in points]) for k in (step, "l2"))
        x, y = x-x.mean(), y-y.mean()
        add(case, "observed_l2_order", np.dot(x, y)/np.dot(x, x), "1", source + ".csv")

    for r in read("phase3_analytical_errors"):
        add(r["case"], "analytical_relative_l2_error", r["relative_l2"], "1", "phase3_analytical_errors.csv")

    aircraft = read("phase4_metrics")
    with np.load(TABLES / "phase4_waveforms.npz") as data:
        for roll, series in zip(data["roll_deg"], data["pressure_pa"]):
            case = f"LM1021 roll {roll:g} deg"
            records = [r for r in aircraft if float(r["roll_deg"]) == roll]
            for r, p in zip(records, series, strict=True):
                values = pressure_metrics(data["retarded_time_s"], p)
                np.testing.assert_allclose(values, [float(r[k]) for k in BULK], rtol=1e-12)
            for key, value, unit in zip(BULK, values, UNITS):
                add(case, key, value, unit, "phase4_waveforms.npz")
            gap = max(float(r[f"change_{k}"]) for r in records if float(r["sigma"]) > 0 for k in BULK)
            add(case, "maximum_bulk_grid_change", 100*gap, "%", "phase4_metrics.csv")

    manifest = json.loads((TABLES / "phase5_manifest.json").read_text(encoding="utf-8"))
    verification = read("phase5_verification")
    with np.load(TABLES / "phase5_waveforms.npz") as data:
        for case in manifest["finalists"]:
            values = []
            for nodes in (32769, 65537):
                values.append(pressure_metrics(data[f"tau_{nodes}"], data[f"pressure_{case}_{nodes}"][-1]))
            coarse, fine = values
            records = [r for r in verification if r["design"] == case]
            final = {r["metric"]: r for r in records if float(r["sigma"]) == 1}
            for key, old, new, unit in zip(BULK, coarse, fine, UNITS):
                r = final[key]
                base_old, base_new = float(r["baseline_coarse"]), float(r["baseline_fine"])
                reduction = 100*(base_new-new)/base_new
                allowance = 100*(abs(base_new-base_old)+abs(new-old))/base_new
                np.testing.assert_allclose([old, new, reduction, allowance],
                                           [float(r[k]) for k in ("candidate_coarse", "candidate_fine",
                                                                  "reduction_pct", "uncertainty_pct")],
                                           rtol=1e-12)
                add(case, key, new, unit, "phase5_waveforms.npz")
                add(case, f"{key}_reduction", reduction, "%", "phase5_verification.csv")
                add(case, f"{key}_grid_allowance", allowance, "percentage points", "phase5_verification.csv")
            gap = max(float(r["grid_gap"]) for r in records if float(r["sigma"]) > 0)
            add(case, "maximum_bulk_grid_change", 100*gap, "%", "phase5_verification.csv")
    return rows


def audit(check):
    rows = summary_rows()
    inputs = hashes([ROOT / "run_all.py", ROOT / "studies/audit.py", ROOT / "requirements.txt",
                     ROOT / "check_model.py", ROOT / "check_solver.py"])
    if check:
        saved = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if saved != dict(inputs=inputs, outputs=hashes(generated_files())):
            raise ValueError("Stale project manifest or changed artifact")
        expected = read("summary")
        if len(expected) != len(rows):
            raise ValueError("Incomplete project summary")
        for a, b in zip(expected, rows):
            if any(a[k] != b[k] for k in ("case", "metric", "unit", "source")):
                raise ValueError("Project summary labels changed")
            np.testing.assert_allclose(float(a["value"]), b["value"], rtol=1e-12)
    else:
        with SUMMARY.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        MANIFEST.write_text(json.dumps(dict(inputs=inputs, outputs=hashes(generated_files())), indent=2)
                            + "\n", encoding="utf-8")
    print("PASS independent convergence fits, pressure quadrature, mitigation arithmetic and project inventory")


if __name__ == "__main__":
    try:
        audit("--check" in sys.argv[1:])
    except (OSError, ValueError, KeyError, AssertionError) as error:
        sys.exit(f"FAIL project audit: {error}")
