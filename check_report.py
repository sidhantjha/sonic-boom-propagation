import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch

import numpy as np

import check_optimization as optimization
from src.solver import solve

TABLES = Path(__file__).resolve().parent / "results" / "tables"


def rows(name):
    with (TABLES / f"{name}.csv").open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class ReportChecks(TestCase):
    def check_history(self, pressure, time, row):
        left, right = pressure[:-1], pressure[1:]
        integral = np.sum(np.diff(time) * (left**2 + left * right + right**2) / 3)
        keys = ("positive_pa", "negative_pa", "peak_to_peak_pa", "squared_pa2_s")
        np.testing.assert_allclose(
            [pressure.max(), -pressure.min(), np.ptp(pressure), integral],
            [float(row[key]) for key in keys],
            rtol=1e-10,
            atol=0,
        )

    def test_pressure_metrics(self):
        with np.load(TABLES / "phase4_waveforms.npz") as data:
            baseline = rows("phase4_metrics")
            self.assertEqual(len(baseline), 12)
            for row in baseline:
                roll = list(data["roll_deg"]).index(int(row["roll_deg"]))
                plane = list(data["sigma"]).index(float(row["sigma"]))
                self.check_history(
                    data["pressure_pa"][roll, plane], data["retarded_time_s"], row
                )
        with np.load(TABLES / "phase5_waveforms.npz") as data:
            finalists = [
                row for row in rows("phase5_propagation") if row["nodes"] == "65537"
            ]
            self.assertEqual(len(finalists), 12)
            for row in finalists:
                plane = list(data["sigma"]).index(float(row["sigma"]))
                pressure = data[f"pressure_{row['design']}_65537"][plane]
                self.check_history(pressure, data["tau_65537"], row)

    def test_periodic_profiles(self):
        rng = np.random.default_rng(370)
        for n in (3, 7, 24, 63, 128):
            grid = np.arange(n) / n
            for viscosity in (0.0, 1e-4, 1e-3, 0.08):
                for case in range(10):
                    with self.subTest(n=n, viscosity=viscosity, case=case):
                        initial = rng.uniform(-2, 2, n) if case else np.zeros(n)
                        locations, states, stats = solve(
                            initial,
                            grid,
                            viscosity,
                            0.025,
                            "periodic",
                            [0.025, 0.005, 0.015, 0, 0.005],
                        )
                        np.testing.assert_array_equal(
                            locations, [0, 0.005, 0.015, 0.025]
                        )
                        np.testing.assert_allclose(
                            states.sum(axis=1), initial.sum(), atol=1e-12, rtol=0
                        )
                        self.assertLessEqual(states.max(), initial.max() + 1e-13)
                        self.assertGreaterEqual(states.min(), initial.min() - 1e-13)
                        self.assertLessEqual(
                            np.diff((states**2).sum(axis=1)).max(), 1e-12
                        )
                        self.assertLessEqual(stats["max_stability"], 0.8 + 1e-12)

    def test_invalid_inputs(self):
        for kwargs in (
            dict(wave_speed_bound=0.01),
            dict(max_step=0),
            dict(output_locations=[0.2]),
            dict(boundary="zero"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                solve(
                    [1.0, 0.0, 0.0],
                    [0.0, 0.5, 1.0],
                    0.001,
                    0.1,
                    **({"boundary": "periodic"} | kwargs),
                )

    def test_knot_validation(self):
        tables = optimization.read_tables()
        original = optimization.numeric_rows

        def changed_rows(name):
            records = original(name)
            if name == "source_knots":
                i = (
                    next(i for i, row in enumerate(records) if row["design"] == "D01")
                    + 3
                )
                if change == "missing":
                    records.pop(i)
                elif change == "swap":
                    records[i], records[i + 1] = records[i + 1], records[i]
                else:
                    records[i]["xi"] += (
                        1e-12 if change == "perturbation" else np.finfo(float).eps
                    )
            return records

        for change in ("roundoff", "perturbation", "missing", "swap"):
            with (
                self.subTest(change=change),
                patch.object(optimization, "numeric_rows", changed_rows),
            ):
                with redirect_stdout(io.StringIO()):
                    if change == "roundoff":
                        optimization.validate(tables)
                    else:
                        with self.assertRaisesRegex(ValueError, "D01 saved knot array"):
                            optimization.validate(tables)

    def test_finalist_tradeoffs(self):
        data = rows("phase5_verification")
        ranges = {}
        for design in ("D21", "D32"):
            final = [
                r for r in data if r["design"] == design and float(r["sigma"]) == 1
            ]
            self.assertEqual(len(final), 4)
            for row in final:
                fine, coarse, candidate, previous = [
                    float(row[key])
                    for key in (
                        "baseline_fine",
                        "baseline_coarse",
                        "candidate_fine",
                        "candidate_coarse",
                    )
                ]
                gap = fine - candidate
                allowance = abs(fine - coarse) + abs(candidate - previous)
                self.assertAlmostEqual(allowance, float(row["uncertainty"]), places=10)
                self.assertGreater(abs(gap), 2 * allowance)
                self.assertEqual(
                    gap > 0,
                    design == "D21"
                    or row["metric"] in ("peak_to_peak_pa", "negative_pa"),
                )
                if row["metric"] == "peak_to_peak_pa":
                    ranges[design] = candidate, abs(candidate - previous)
        separation = ranges["D21"][0] - ranges["D32"][0]
        self.assertGreater(separation, 0)
        self.assertLess(separation, ranges["D21"][1] + ranges["D32"][1])


if __name__ == "__main__":
    main(verbosity=2)
