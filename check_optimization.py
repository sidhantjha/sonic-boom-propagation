"""Run or validate Phase 5 LM1021 sensitivity and waveform optimization."""

import argparse
import csv
import json
import platform
from time import perf_counter

import matplotlib
import numpy as np
import scipy

import check_aircraft as phase4
from check_convergence import FIGURES, ROOT, TABLES, hashes, read_tables
from check_setup import check_integrity, require
import config
from src import model
from studies.grid_resolution import BULK, BULK_LIMIT, PLANES, metrics
from studies import optimization as opt
from studies import sensitivity as sens


MANIFEST = TABLES / "phase5_manifest.json"
PROFILES = TABLES / "phase5_waveforms.npz"
CACHE = TABLES / ".phase5_cache"
TABLE_NAMES = ("designs", "propagation", "sensitivity", "verification", "boundary", "source_knots")
FIGURE_NAMES = ("waveform_families", "sensitivity", "optimization_landscape",
                "optimization_history", "optimized_propagation", "metric_comparison",
                "optimization_verification")
NUMERICAL_INPUTS = (
    "config.py", "src/model.py", "src/solver.py", "src/waveforms.py",
    "studies/optimization.py", "studies/sensitivity.py", "studies/grid_resolution.py",
    "studies/verification.py", "data/raw/lm1021_dpp.plt", "data/raw/standard_atmo.txt",
)
OTHER_INPUTS = (
    "check_optimization.py", "studies/phase5_plots.py", "check_aircraft.py", "check_setup.py",
    "check_convergence.py", "data/sources.json", "results/tables/phase4_metrics.csv",
    "results/tables/phase4_waveforms.npz", "results/tables/phase3_grid_resolution.csv",
    "results/tables/phase3_boundary_independence.csv",
)


def table_path(name):
    return TABLES / f"phase5_{name}.csv"


def output_files():
    return ([table_path(name) for name in TABLE_NAMES] + [PROFILES] +
            [FIGURES / f"phase5_{name}.{ext}" for name in FIGURE_NAMES for ext in ("png", "pdf")])


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write_csv(name, rows):
    with table_path(name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def phase4_baseline(source, scales):
    baseline = [r for r in read_csv(phase4.METRICS) if float(r["roll_deg"]) == 0]
    with np.load(phase4.PROFILES) as saved:
        grid = saved["xi"]
        require(np.array_equal(saved["sigma"], PLANES), "Phase 4 saved planes differ")
        pressure = saved["pressure_pa"][list(saved["roll_deg"]).index(0)]
    states = pressure/scales["pressure_pa"]
    require(np.allclose(states[0], np.interp(grid, *source, left=0, right=0), rtol=0, atol=2e-14),
            "Zero-parameter design fails initial baseline reproduction")
    for row, u in zip(baseline, states):
        values = metrics(grid, u, scales)
        require(all(np.isclose(values[k], float(row[k]), rtol=1e-12) for k in BULK),
                "Phase 4 arrays do not reproduce original bulk metrics")
    return grid, states, baseline


def collect(phase3, provenance):
    source, scales = opt.source_waveform()
    grid4, states4, phase4_rows = phase4_baseline(source, scales)
    design_order = (opt.BASELINE, *(d for d in opt.designs() if d != opt.BASELINE))
    ids = {d: f"D{i:02d}" for i, d in enumerate(design_order)}
    shapes, design_rows, source_rows = {}, {}, []
    for design in design_order:
        x, u, shift = opt.shaped_waveform(source, design)
        shapes[design] = x, u
        values = metrics(x, u, scales)
        design_rows[design] = dict(design=ids[design], **dict(zip(opt.PARAMETERS, design)),
                                   **opt.constraints(source, x, u, shift),
                                   **{f"initial_{key}": values[key] for key in BULK})
        source_rows.extend(dict(design=ids[design], xi=xi, u=value,
                                retarded_time_s=xi*scales["time_s"],
                                pressure_pa=value*scales["pressure_pa"])
                           for xi, value in zip(x, u))

    calculations, arrays = {}, {"sigma": np.array(PLANES)}
    feasible = [d for d in design_order if design_rows[d]["feasible"]]
    require(opt.BASELINE in feasible and len(feasible) >= 7, "Insufficient feasible designs")
    print(f"{len(feasible)}/{len(design_order)} feasible designs before propagation.", flush=True)
    max_amplitude = opt.PEAK_LIMIT*np.max(np.abs(source[1]))
    width = config.DOMAIN[1]-config.DOMAIN[0]
    estimate = sum(n * (config.MAX_PROPAGATION /
                       model.propagation_step(width/(n-1), max_amplitude, config.VISCOSITY)[2] + 8)
                   for n in opt.SEARCH_GRIDS[:2]) * len(feasible)
    print(f"Ranking-grid cost ceiling: {estimate/1e9:.3f} billion node-steps.", flush=True)

    def evaluate(design, nodes, nu=config.VISCOSITY):
        key = design, nodes, nu
        if key in calculations:
            return calculations[key]
        x, u = shapes[design]
        require(design_rows[design]["feasible"], f"Infeasible propagated design {ids[design]}")
        if design == opt.BASELINE and nu == config.VISCOSITY and nodes in opt.VERIFY_GRIDS:
            grid = model.uniform_grid(nodes-1)
            initial = np.interp(grid, x, u, left=0, right=0)
            if nodes == opt.VERIFY_GRIDS[-1]:
                old = phase4_rows
                arrays[f"pressure_{ids[design]}_{nodes}"] = states4*scales["pressure_pa"]
                require(np.array_equal(grid, grid4), "Incompatible Phase 4 grid")
            else:
                old = [r for r in phase3["grid_resolution"]
                       if r["case"] == "Baseline" and r["nodes"] == nodes and r["viscosity"] == nu]
                padding = {r["sigma"]: r["edge_relative_amplitude"]
                           for r in phase3["boundary_independence"] if r["case"] == "Baseline"}
                old = [dict(r, edge_relative_amplitude=padding[r["sigma"]]) for r in old]
            require([float(r["sigma"]) for r in old] == list(PLANES), "Cached baseline planes differ")
            rows = [dict(sigma=float(r["sigma"]), distance_m=float(r["sigma"])*scales["distance_m"],
                         **{k: float(r[k]) for k in (*BULK, "max_gradient_pa_per_s", "front_width_s",
                             "steps", "min_step", "max_step", "max_stability", "seconds")},
                         signed_integral=float(np.trapezoid(initial, grid)) if not float(r["sigma"]) else "",
                         edge_ratio=float(r["edge_relative_amplitude"]),
                         estimated_steps=float(r.get("estimated_steps", r["steps"]))) for r in old]
            reused = 1
        else:
            grid, states, stats = sens.integrate(
                x, u, nodes, nu, cache=CACHE, provenance=provenance,
            )
            initial, reused = states[0], 0
            rows = sens.summarize(grid, states, scales, stats)
            if nodes >= opt.VERIFY_GRIDS[0]:
                suffix = f"{ids[design]}_{nodes}" if nu == config.VISCOSITY else f"nu{nu:g}_{nodes}"
                arrays[f"pressure_{suffix}"] = states*scales["pressure_pa"]
        energy_error, signed_error = sens.sampled_errors(grid, initial, source)
        require(max(energy_error, signed_error) <= opt.SAMPLED_TOL,
                f"Grid sampling violates initial constraints for {ids[design]} at {nodes:,} nodes")
        if nodes >= opt.VERIFY_GRIDS[0]:
            arrays[f"tau_{nodes}"] = grid*scales["time_s"]
        calculations[key] = [dict(design=ids[design], nodes=nodes, viscosity=nu, reused=reused,
                                 sampled_energy_error=energy_error, sampled_signed_error=signed_error,
                                 **row) for row in rows]
        return calculations[key]

    print("Ranking feasible designs on 4,097 and 8,193 nodes and screening leaders at 16,385.", flush=True)
    rank, overlap, shortlisted, finalists = opt.search(evaluate, feasible)
    for order, design in enumerate(feasible, 1):
        design_rows[design]["search_order"] = order
    for design in design_order:
        row = design_rows[design]
        row.update(search_order=row.get("search_order", ""), shortlisted=int(design in shortlisted),
                   finalist=int(design in finalists))
        for n in opt.SEARCH_GRIDS:
            group = calculations.get((design, n, config.VISCOSITY))
            row[f"objective_{n}"] = group[-1][opt.OBJECTIVE] if group else ""
    print("Finalists:", ", ".join(f"{ids[d]} {d}" for d in finalists), flush=True)
    coarse_n, fine_n = opt.VERIFY_GRIDS
    baseline_coarse, baseline_fine = [evaluate(opt.BASELINE, n) for n in opt.VERIFY_GRIDS]
    verification, boundaries = [], []
    qualified = []
    screen = opt.SEARCH_GRIDS[-1]
    for design in finalists:
        print(f"Verifying {ids[design]} at both production grids.", flush=True)
        coarse, fine = [evaluate(design, n) for n in opt.VERIFY_GRIDS]
        grid, states, _ = sens.integrate(*shapes[design], screen, config.VISCOSITY,
                                         cache=CACHE, provenance=provenance)
        extension = (screen-1)//8
        enlarged, other, extended_stats = sens.integrate(
            *shapes[design], screen, config.VISCOSITY, cache=CACHE,
            provenance=provenance, extension=extension,
        )
        common = slice(extension, extension + screen)
        require(np.array_equal(enlarged[common], grid), "Misaligned boundary grids")
        padded_error = np.max(np.abs(other[:, common]-states), axis=1)/np.max(np.abs(states), axis=1)
        for i, sigma in enumerate(PLANES):
            boundaries.append(dict(design=ids[design], sigma=sigma, nodes=screen,
                                   extended_nodes=enlarged.size, relative_linf=padded_error[i],
                                   fine_edge_ratio=fine[i]["edge_ratio"], **extended_stats))
        gap = sens.bulk_gap(coarse, fine)
        passed = (gap < BULK_LIMIT and max(padded_error) < config.BOUNDARY_ERROR_LIMIT
                  and max(r["edge_ratio"] for r in fine) < config.BOUNDARY_ERROR_LIMIT)
        if passed:
            qualified.append((fine[-1][opt.OBJECTIVE], design))
        for old, new, base_old, base_new in zip(coarse, fine, baseline_coarse, baseline_fine):
            for metric in BULK:
                difference = base_new[metric] - new[metric]
                uncertainty = abs(base_new[metric]-base_old[metric]) + abs(new[metric]-old[metric])
                direction = ("reduction" if difference > 2*uncertainty else
                             "increase" if difference < -2*uncertainty else "unresolved")
                verification.append(dict(
                    design=ids[design], sigma=new["sigma"], metric=metric, coarse_nodes=coarse_n,
                    fine_nodes=fine_n, baseline_coarse=base_old[metric], baseline_fine=base_new[metric],
                    candidate_coarse=old[metric], candidate_fine=new[metric], difference=difference,
                    reduction_pct=100*difference/base_new[metric], uncertainty=uncertainty,
                    uncertainty_pct=100*uncertainty/base_new[metric],
                    grid_gap=abs(old[metric]/new[metric]-1), qualified=int(passed),
                    conclusion=direction if passed else "unqualified",
                ))
    require(qualified, "Neither finalist satisfied grid and boundary qualification")
    winner = min(qualified)[1]
    print(f"Best qualified modified candidate: {ids[winner]} {winner}.", flush=True)

    sensitivity = []
    for family, design, nu in sens.cases():
        if design not in feasible:
            direction = np.sign(design)
            design = max((d for d in feasible if np.array_equal(np.sign(d), direction)),
                         key=lambda d: np.linalg.norm(d))
        group = evaluate(design, screen, nu)
        if family == "Viscosity" and nu == sens.REPRESENTATIVE_VISCOSITY:
            refined = evaluate(design, coarse_n, nu)
            gap = sens.bulk_gap(group, refined)
            sensitivity.extend(dict(family=family, qualified=0, comparison_gap=gap, **r) for r in group)
            group = refined
        else:
            gap = ""
        sensitivity.extend(dict(family=family, qualified=int(gap != "" and gap < BULK_LIMIT),
                                comparison_gap=gap, **r) for r in group)
    sensitivity.extend(dict(family="Original", qualified=1,
                            comparison_gap=sens.bulk_gap(baseline_coarse, baseline_fine), **r)
                       for r in baseline_fine)
    for design in (opt.BASELINE, winner):
        x, u = shapes[design]
        arrays[f"source_{ids[design]}"] = np.stack((x*scales["time_s"], u*scales["pressure_pa"]))
    tables = dict(designs=list(design_rows.values()), propagation=[
        row for group in calculations.values() for row in group], sensitivity=sensitivity,
        verification=verification, boundary=boundaries, source_knots=source_rows)
    summary = dict(winner=ids[winner], finalists=[ids[d] for d in finalists], ranking_rho=rank,
                   top_six_overlap=overlap, feasible=len(feasible))
    return tables, arrays, summary


def run(phase3):
    from studies.phase5_plots import draw_figures

    start = perf_counter()
    numerical = hashes([ROOT / p for p in NUMERICAL_INPUTS])
    dependencies = [ROOT / p for p in (*NUMERICAL_INPUTS, *OTHER_INPUTS)]
    inputs = hashes(dependencies)
    provenance = dict(inputs=numerical, python=platform.python_version(), numpy=np.__version__)
    tables, arrays, summary = collect(phase3, provenance)
    for name, rows in tables.items():
        write_csv(name, rows)
    np.savez_compressed(PROFILES, **arrays)
    draw_figures(tables, arrays, summary, FIGURES)
    require(inputs == hashes(dependencies), "Phase 5 dependencies changed during generation")
    data = dict(**summary, inputs=inputs, outputs=hashes(output_files()), python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, matplotlib=matplotlib.__version__,
                seconds=perf_counter()-start)
    temporary = MANIFEST.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)


def numeric_rows(name):
    labels = {"design", "family", "metric", "conclusion"}
    return [{k: v if k in labels or v == "" else float(v) for k, v in row.items()}
            for row in read_csv(table_path(name))]


def validate(phase3):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    require(manifest["inputs"] == hashes([ROOT / p for p in (*NUMERICAL_INPUTS, *OTHER_INPUTS)]),
            "Phase 5 inputs changed. Run python check_optimization.py --full.")
    require(manifest["outputs"] == hashes(output_files()), "A Phase 5 artifact has changed")
    tables = {name: numeric_rows(name) for name in TABLE_NAMES}
    for rows in tables.values():
        require(rows and all(np.isfinite(v) for r in rows for v in r.values() if isinstance(v, float)),
                "Empty table or nonfinite Phase 5 result")

    source, scales = opt.source_waveform()
    grid4, states4, original = phase4_baseline(source, scales)
    ordered = tables["designs"]
    require(len(ordered) == len(opt.designs()), "Wrong number of lattice designs")
    designs = {r["design"]: tuple(r[k] for k in opt.PARAMETERS) for r in ordered}
    require(set(designs.values()) == set(opt.designs()) and designs["D00"] == opt.BASELINE,
            "Wrong initial design lattice")
    require(np.allclose(opt.integrals(np.array([0., 1.]), np.array([1., 0.])), [0.5, 1/3, 0.25]),
            "Piecewise-linear integral check failed")
    print("PASS 04 Waveform parameterization and exact segment integrals")

    initial = {key: [r for r in tables["source_knots"] if r["design"] == key] for key in designs}
    feasible = set()
    for row in ordered:
        key = row["design"]
        x, u, shift = opt.shaped_waveform(source, designs[key])
        require(np.all(np.diff(x) > 0) and np.array_equal(np.sign(u), np.sign(source[1])),
                f"{key} changes source knot ordering or signs")
        knots = np.column_stack([x, u])
        saved = np.asarray([[r["xi"], r["u"]] for r in initial[key]])
        # Allow a few rounding errors in order-one nondimensional knots, even near zero.
        require(saved.shape == knots.shape and
                np.allclose(saved, knots, rtol=0, atol=8 * np.finfo(float).eps),
                f"{key} saved knot array disagrees with its design")
        checks = opt.constraints(source, x, u, shift)
        require(all(np.isclose(row[k], v, rtol=1e-12, atol=1e-14) for k, v in checks.items()),
                f"{key} constraint measurements disagree")
        expected = metrics(x, u, scales)
        require(all(np.isclose(row[f"initial_{k}"], expected[k], rtol=1e-12) for k in BULK),
                f"{key} initial pressure metrics disagree")
        if checks["feasible"]:
            feasible.add(key)
    require("D00" in feasible and len(feasible) == manifest["feasible"],
            "Original must be feasible and manifest must match feasible count")
    print(f"PASS 05 Initial constraints: {len(feasible)}/{len(designs)} feasible designs")

    groups = {}
    for r in tables["propagation"]:
        key = (r["design"], int(r["nodes"]), r["viscosity"])
        groups.setdefault(key, []).append(r)
        require(r["design"] in feasible and max(r["sampled_energy_error"], r["sampled_signed_error"])
                <= opt.SAMPLED_TOL, "Propagated design violates the initial constraints")
        require(0 < r["max_stability"] <= config.STEP_SAFETY + config.ROUND_OFF_TOLERANCE
                and r["steps"] > 0 and r["min_step"] > 0, "Propagation stability or steps failed")
        require(np.isclose(r["positive_pa"]+r["negative_pa"], r[opt.OBJECTIVE], rtol=1e-12),
                "Peak-to-peak calculation disagrees with pressure extrema")
    require(all([r["sigma"] for r in rows] == list(PLANES) for rows in groups.values()),
            "A propagation run is missing planes")
    print(f"PASS 06 Finite stable propagation and input sampling on {len(groups)} configurations")

    for family, start, nu in sens.cases():
        subset = [r for r in tables["sensitivity"] if r["family"] == family
                  and r["viscosity"] == nu and r["nodes"] == opt.SEARCH_GRIDS[-1]
                  and np.array_equal(np.sign(start), np.sign(designs[r["design"]]))]
        require([r["sigma"] for r in subset] == list(PLANES), f"Missing sensitivity case {family}")
    high_n = opt.VERIFY_GRIDS[0]
    high_nu = sens.REPRESENTATIVE_VISCOSITY
    representative = [r for r in tables["sensitivity"] if r["family"] == "Viscosity"
                      and r["viscosity"] == high_nu and r["nodes"] == high_n]
    comparison = sens.bulk_gap(groups["D00", opt.SEARCH_GRIDS[-1], high_nu],
                               groups["D00", high_n, high_nu])
    require([r["sigma"] for r in representative] == list(PLANES)
            and all(np.isclose(r["comparison_gap"], comparison)
                    and r["qualified"] == (comparison < BULK_LIMIT) for r in representative),
            "Missing or incorrect viscosity qualification")
    print(f"PASS 07 Shape, spacing, distance and viscosity sensitivity; ν={high_nu:g} grid gap {comparison:.3%}")

    for row in ordered:
        for n in opt.SEARCH_GRIDS:
            saved = row[f"objective_{n}"]
            group = groups.get((row["design"], n, config.VISCOSITY))
            if saved != "":
                require(group and saved == group[-1][opt.OBJECTIVE], "Incorrect search objective")
        if row["design"] in feasible:
            require(all(row[f"objective_{n}"] != "" for n in opt.SEARCH_GRIDS[:2]),
                    "A feasible design was not evaluated on both ranking grids")

    finalists = manifest["finalists"]
    winner = manifest["winner"]
    coarse, fine = opt.VERIFY_GRIDS
    propagation_count = 0
    with np.load(PROFILES) as data:
        require(np.array_equal(data["sigma"], PLANES), "Wrong saved waveform planes")
        require(np.array_equal(data[f"tau_{fine}"], grid4*scales["time_s"]) and
                np.allclose(data[f"pressure_D00_{fine}"], states4*scales["pressure_pa"], rtol=1e-13),
                "Phase 5 baseline arrays differ from Phase 4")
        checks = [(key, n, config.VISCOSITY, f"{key}_{n}") for key in finalists for n in (coarse, fine)]
        checks += [("D00", fine, config.VISCOSITY, f"D00_{fine}"),
                   ("D00", high_n, high_nu, f"nu{high_nu:g}_{high_n}")]
        for key, n, nu, suffix in checks:
            tau, pressure = data[f"tau_{n}"], data[f"pressure_{suffix}"]
            require(tau.shape == (n,) and pressure.shape == (len(PLANES), n)
                    and np.all(np.diff(tau) > 0) and np.isfinite(pressure).all(), "Invalid waveform arrays")
            for p, row in zip(pressure, groups[key, n, nu]):
                a, b = p[:-1], p[1:]
                squared = np.sum(np.diff(tau)*(a*a+a*b+b*b))/3
                require(np.allclose([p.max(), -p.min(), np.ptp(p), squared],
                                    [row[k] for k in BULK], rtol=1e-12, atol=0),
                        "Saved pressure arrays disagree with reported bulk metrics")
                propagation_count += 1
    require(all(float(original[-1][k]) == groups["D00", fine, config.VISCOSITY][-1][k] for k in BULK),
            "Final baseline shifted from saved Phase 4 values")
    for n in opt.SEARCH_GRIDS:
        old = [r for r in phase3["grid_resolution"] if r["case"] == "Baseline" and r["nodes"] == n]
        require(len(old) == len(PLANES) and all(
            a["sigma"] == b["sigma"] and all(np.isclose(a[k], b[k], rtol=1e-9) for k in BULK)
            for a, b in zip(old, groups["D00", n, config.VISCOSITY])
        ), "Independently propagated original does not reproduce the Phase 3 baseline")
    print("PASS 03 Original source and propagated Phase 4 baseline reproduced from saved arrays")
    print(f"PASS 08 Search objective and four bulk metrics recomputed at {propagation_count} saved planes")

    require(len(finalists) == len(set(finalists)) == 2 and
            len(tables["verification"]) == len(finalists)*len(PLANES)*len(BULK) and
            len(tables["boundary"]) == len(finalists)*len(PLANES), "Incomplete finalist verification")
    gaps = {key: sens.bulk_gap(groups[key, coarse, config.VISCOSITY],
                               groups[key, fine, config.VISCOSITY]) for key in finalists}
    qualified = sorted((groups[key, fine, config.VISCOSITY][-1][opt.OBJECTIVE], key)
                       for key in finalists if gaps[key] < BULK_LIMIT)
    require(qualified and winner == qualified[0][1], "Winner is not the best qualified fine-grid design")
    print("PASS 09 Final grid qualification: " + ", ".join(f"{k} {v:.3%}" for k, v in gaps.items()))

    for row in tables["boundary"]:
        key, index = row["design"], PLANES.index(row["sigma"])
        require(row["relative_linf"] < config.BOUNDARY_ERROR_LIMIT and
                row["fine_edge_ratio"] == groups[key, fine, config.VISCOSITY][index]["edge_ratio"]
                < config.BOUNDARY_ERROR_LIMIT, "Boundary contamination exceeds tolerance")
    print("PASS 10 Aligned enlarged-domain comparisons and negligible fine-grid edge amplitudes")

    for row in tables["verification"]:
        key, k, index = row["design"], row["metric"], PLANES.index(row["sigma"])
        bc, bf, cc, cf = [groups[d, n, config.VISCOSITY][index][k]
                          for d, n in (("D00", coarse), ("D00", fine), (key, coarse), (key, fine))]
        allowance = abs(bf-bc) + abs(cf-cc)
        direction = ("reduction" if bf-cf > 2*allowance else
                     "increase" if bf-cf < -2*allowance else "unresolved")
        if not row["qualified"]:
            direction = "unqualified"
        require(np.allclose([bc, bf, cc, cf, bf-cf, 100*(bf-cf)/bf, allowance, 100*allowance/bf],
                            [row[n] for n in ("baseline_coarse", "baseline_fine", "candidate_coarse",
                             "candidate_fine", "difference", "reduction_pct", "uncertainty",
                             "uncertainty_pct")], rtol=1e-12, atol=0) and
                row["qualified"] == (gaps[key] < BULK_LIMIT) and row["conclusion"] == direction,
                "Incorrect improvement or uncertainty")
    result = next(r for r in tables["verification"]
                  if r["design"] == winner and r["sigma"] == 1 and r["metric"] == opt.OBJECTIVE)
    conclusion = ("resolved reduction" if result["difference"] > 2*result["uncertainty"]
                  else "no resolved reduction")
    print(f"PASS 11 {winner}: {result['reduction_pct']:+.3f}% peak-to-peak change as reduction, "
          f"{result['uncertainty_pct']:.3f} percentage-point grid allowance ({conclusion})")
    print("PASS 12 Six CSVs, waveform arrays, fourteen figures, and provenance verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="run studies and regenerate artifacts")
    args = parser.parse_args()
    try:
        check_integrity()
        print("PASS 01 NASA source integrity")
        phase3 = read_tables()
        phase4.validate()
        print("PASS 02 Phase 3 and Phase 4 compatibility")
        if args.full:
            run(phase3)
        validate(phase3)
    except (OSError, ValueError, KeyError, FloatingPointError) as error:
        print(f"FAIL Phase 5: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
