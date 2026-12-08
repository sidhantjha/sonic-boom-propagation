"""Run Phase 2 solver checks and write preliminary verification figures."""

from time import perf_counter

import numpy as np

import config
from check_setup import check_integrity, require, save_figure
from src import model, waveforms
from src.solver import solve
from studies.verification import periodic_exact, traveling_shock


def make_figures(shock, periodic, conservation):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for name, title, case in (
        ("traveling_shock", "Viscous traveling shock", shock),
        ("periodic_exact", "Periodic Cole–Hopf solution", periodic),
    ):
        grid, sigma, numerical, exact = case
        fig, (axis, error_axis) = plt.subplots(2, 1, figsize=(8, 6), sharex=True, layout="constrained")
        axis.plot(grid, exact, color="0.2", lw=2, label="Exact")
        axis.plot(grid, numerical, "--", color="C0", lw=1.6, label="SSPRK2 + Rusanov")
        axis.set(title=f"{title} at σ = {sigma:g}", ylabel="Amplitude u")
        axis.legend()
        error_axis.plot(grid, numerical - exact, color="C1")
        error_axis.axhline(0, color="0.4", lw=0.8)
        error_axis.set(xlabel="Waveform coordinate ξ (dimensionless)", ylabel="Numerical − exact")
        for panel in (axis, error_axis):
            panel.grid(alpha=0.2)
        save_figure(plt, fig, f"phase2_{name}.png")

    sigma, mass_drift, energy = conservation
    fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True, layout="constrained")
    fig.suptitle("Periodic mass conservation and squared-amplitude decay")
    axes[0].plot(sigma, mass_drift / np.finfo(float).eps, "o-", markersize=3)
    axes[0].set_ylabel("Mass drift / (ε × initial L¹ mass)")
    axes[1].plot(sigma, energy / energy[0], "o-", markersize=3)
    axes[1].set(ylabel="Squared integral / initial value", xlabel="Propagation coordinate σ (dimensionless)")
    for axis in axes:
        axis.grid(alpha=0.2)
    save_figure(plt, fig, "phase2_conservation.png")


def main():
    passed = 0
    failures = 0
    diagnostics = {}

    def check(number, label, action):
        nonlocal passed, failures
        try:
            result = action()
        except Exception as error:
            failures += 1
            print(f"FAIL {number:02d} {label}: {error}")
            return None
        passed += 1
        print(f"PASS {number:02d} {label}")
        return result

    def run(name, *args, **kwargs):
        start = perf_counter()
        locations, states, stats = solve(*args, **kwargs)
        diagnostics[name] = stats
        print(f"  {name}: {stats['steps']} steps, {perf_counter() - start:.3f} s, "
              f"k={stats['min_step']:.5g} to {stats['max_step']:.5g}, "
              f"max C+2r={stats['max_stability']:.12g}")
        return locations, states

    def regression():
        check_integrity()
        signatures, metadata = waveforms.load_pressure_signatures()
        x, ratio = waveforms.select_signature(signatures, 0).T
        atmosphere = model.reference_atmosphere(metadata["cruise_altitude_m"])
        scales = model.reference_scales(atmosphere, metadata)
        sample_x, sample_u, _ = model.nondimensionalize(
            model.axial_to_retarded_time(x, x[0], scales["aircraft_speed_m_s"]),
            model.pressure_from_ratio(ratio, atmosphere["pressure_pa"]), 0, scales,
        )
        grid = model.uniform_grid(config.GRID_INTERVALS)
        initial = model.initial_condition(grid, sample_x, sample_u)
        locations, states = run("Phase 1 input interface", initial, grid, config.VISCOSITY, 0)
        require(locations.tolist() == [0.0] and np.array_equal(states[0], initial),
                "Phase 1 grid or initial condition changed at solver startup")
        print(f"  NASA checksums match and the {grid.size}-node Phase 1 input is accepted")

    check(1, "Imports and Phase 0/1 compatibility", regression)
    grid = np.linspace(-2, 2, 200, endpoint=False)

    def constant():
        initial = np.full_like(grid, 0.5)
        _, states = run("Constant", initial, grid, 0.03, 0.12, boundary="periodic")
        require(np.array_equal(states[0], initial), "Periodic constant changed")

    def zero():
        initial = np.zeros_like(grid)
        for viscosity in (0.0, 0.03):
            _, states = run(f"Zero, nu={viscosity:g}", initial, grid, viscosity, 0.12)
            require(np.array_equal(states[0], initial), f"Zero state changed at nu={viscosity:g}")

    check(2, "Periodic constant preservation", constant)
    check(3, "Zero solution and zero-rate step", zero)

    def directions():
        pulse = np.maximum(1 - (grid / 0.6)**2, 0)**2
        initial_centroid = np.dot(grid, pulse) / pulse.sum()
        for sign in (1, -1):
            _, states = run(f"Pulse {sign:+d}", sign * pulse, grid, 0, 0.25, boundary="periodic")
            final = states[0]
            shift = np.dot(grid, final) / final.sum() - initial_centroid
            print(f"  Centroid shift for sign {sign:+d}: {shift:+.8f}")
            require(-sign * shift > grid[1] - grid[0], "Pulse traveled in the wrong direction")

    check(4, "Positive moves left and negative moves right", directions)

    def boundary_stages():
        stage_grid = np.array([0.0, 0.5, 1.0])
        initial = np.array([0.2, 0.4, -0.1])
        end = 0.1
        viscosity = 0.03
        calls = []

        def trace(sigma):
            calls.append(sigma)
            return 0.2 + 2 * sigma, -0.1 - 3 * sigma

        # Independent one-interior-node formula with a=0.4 at both stages.
        def derivative(left, middle, right):
            return (right**2 - left**2) / 2 + 0.52 * (right - 2 * middle + left)

        intermediate = initial[1] + end * derivative(*initial)
        expected = 0.5 * (initial[1] + intermediate + end * derivative(0.4, intermediate, -0.4))
        _, states = run("One prescribed-boundary step", initial, stage_grid, viscosity, end, boundary=trace)
        require(calls == [0.0, end] and np.allclose(states[0], [0.4, expected, -0.4], rtol=0, atol=1e-14),
                "Dirichlet traces or the interior SSPRK2 stage disagree with the hand calculation")
        print(f"  Interior value {states[0, 1]:.12f}; independent stage calculation {expected:.12f}")

        def fast_trace(sigma):
            return 40 * sigma, -40 * sigma

        locations, states = run("Increasing boundary speed", np.zeros(3), stage_grid, 0, 0.3,
                                boundary=fast_trace, output_locations=[0.1, 0.2])
        require(diagnostics["Increasing boundary speed"]["steps"] > locations.size and
                np.array_equal(states[:, 0], 40 * locations) and
                np.array_equal(states[:, -1], -40 * locations),
                "Changing boundary did not tighten a trial step or endpoints are incorrect")
        initial = np.array([0.0, 0.4, 0.0])
        _, states = run("Zero Dirichlet stages", initial, stage_grid, viscosity, end, output_locations=[0.05])
        require(np.all(states[:, [0, -1]] == 0) and np.all(states[:, 1] < initial[1]),
                "Zero Dirichlet values changed or interior did not diffuse")

    check(5, "Boundary conditions at integration stages", boundary_stages)

    conservation_grid = np.linspace(0, 2 * np.pi, 480, endpoint=False)
    initial = 0.25 + 0.4 * np.sin(conservation_grid) + 0.1 * np.cos(2 * conservation_grid)
    spacing = conservation_grid[1] - conservation_grid[0]

    def conservation_case():
        locations, states = run("Periodic conservation", initial, conservation_grid, 0.05, 0.73,
                                boundary="periodic", output_locations=np.linspace(0, 0.73, 41))
        mass_drift = (states.sum(axis=1) - initial.sum()) / np.abs(initial).sum()
        energy = spacing * np.sum(states**2, axis=1)
        maximum_drift = np.max(np.abs(mass_drift))
        print(f"  Max mass drift / initial L1 mass: {maximum_drift:.6g}")
        require(maximum_drift <= config.ROUND_OFF_TOLERANCE, "Periodic mass drift exceeds roundoff budget")
        return locations, mass_drift, energy

    conservation = check(6, "Periodic mass conservation", conservation_case)

    def energy_check():
        require(conservation is not None, "Conservation case failed")
        energy = conservation[2]
        increments = np.diff(energy) / energy[0]
        print(f"  Squared integral {energy[0]:.9g} to {energy[-1]:.9g}; "
              f"largest relative increment {increments.max():+.6g}")
        require(increments.max() <= config.ROUND_OFF_TOLERANCE and energy[-1] < energy[0],
                "Squared integral increased above the roundoff budget")

    check(7, "Non-increasing periodic squared integral at sampled planes", energy_check)

    def output_check():
        planes = [0.14, 0.0, 0.033, 0.033, 0.137]
        initial = 0.4 * np.cos(np.pi * grid / 2)
        times, states = run("Requested output planes", initial, grid, 0.04, 0.143,
                           boundary="periodic", output_locations=planes)
        expected = [0, 0.033, 0.137, 0.14, 0.143]
        require(times.tolist() == expected and np.array_equal(states[0], initial),
                "Returned propagation coordinates or initial snapshot are incorrect")
        _, prefix = run("Independent output prefix", initial, grid, 0.04, 0.137,
                        boundary="periodic", output_locations=[0.033])
        require(np.array_equal(prefix[-1], states[2]), "Output state differs from a run ending on that plane")
        print(f"  Exact requested coordinates including final: {expected}")

    check(9, "Exact output locations and output states", output_check)

    def exact_comparison(name, x, sigma, viscosity, exact, boundary, error_limit):
        initial = exact(x, 0, viscosity)
        _, states = run(name, initial, x, viscosity, sigma, boundary=boundary)
        expected = exact(x, sigma, viscosity)
        error = states[0] - expected
        relative_l2 = np.linalg.norm(error) / np.linalg.norm(expected)
        max_error = np.max(np.abs(error))
        scaled_max = max_error / np.ptp(expected)
        print(f"  Relative L2={relative_l2:.6g}, max absolute error={max_error:.6g}, "
              f"max error / exact range={scaled_max:.6g}")
        require(max(relative_l2, scaled_max) < error_limit, f"{name} exceeds the analytical error budget")
        return x, sigma, states[0], expected

    shock_grid = np.linspace(-3, 3, 1201)
    shock_boundary = lambda sigma: traveling_shock(shock_grid[[0, -1]], sigma, 0.05)
    shock = check(10, "Exact viscous traveling shock", lambda: exact_comparison(
        "Traveling shock", shock_grid, 0.6, 0.05, traveling_shock, shock_boundary, 0.01,
    ))
    periodic_grid = np.linspace(0, 2 * np.pi, 640, endpoint=False)
    periodic = check(11, "Independent periodic Cole–Hopf solution", lambda: exact_comparison(
        "Periodic exact", periodic_grid, 1.0, 0.08, periodic_exact, "periodic", 0.005,
    ))

    def stability_check():
        maximum = max(stats["max_stability"] for stats in diagnostics.values())
        print(f"  Maximum C+2r over all runs: {maximum:.15g}")
        require(0 < maximum <= config.STEP_SAFETY + config.ROUND_OFF_TOLERANCE,
                "Combined stability bound exceeded")

    check(8, "Advection and diffusion stability compliance", stability_check)

    def finite_check():
        require(failures == 0, "A solver check failed before finite stages could be confirmed")
        print(f"  Solver checked both RK stages across {sum(s['steps'] for s in diagnostics.values())} steps")

    check(12, "Finite intermediate stages and solutions", finite_check)

    def figures():
        require(all(case is not None for case in (shock, periodic, conservation)), "Missing verification data")
        make_figures(shock, periodic, conservation)

    check(13, "Diagnostic figures", figures)
    print(f"Phase 2 validation: {passed}/13 passed")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
