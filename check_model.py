"""Validate Phase 1 model inputs and plot the initial data."""

from importlib import import_module
import sys

from check_setup import check_integrity, check_sources, require, save_figure


def run_checks(check):
    def archive():
        check_sources()
        check_integrity()

    check("01 NASA archive integrity", archive)
    np, config, model, waveforms = check(
        "02 Project module imports", lambda: tuple(
            import_module(name) for name in ("numpy", "config", "src.model", "src.waveforms")
        ),
    )
    tolerance = config.ROUND_OFF_TOLERANCE

    def close(actual, expected):
        return np.allclose(actual, expected, atol=tolerance, rtol=tolerance)

    signatures, metadata = waveforms.load_pressure_signatures()
    origin = waveforms.select_signature(signatures, 0)[0, 0]
    original = {angle: waveforms.select_signature(signatures, angle).T
                for angle in config.ROLL_ANGLES_DEG}

    def reference_atmosphere():
        altitude = metadata["cruise_altitude_m"]
        ref = model.reference_atmosphere(altitude)
        p, t, rho, c = (ref[key] for key in
                        ("pressure_pa", "temperature_k", "density_kg_m3", "sound_speed_m_s"))
        fraction = (altitude - 11000) / 9000
        expected_p = 22679.54 * (5497.27 / 22679.54)**fraction
        require(close(t, 216.6502) and close(p, expected_p) and 5497.27 < p < 22679.54,
                "Cruise reference does not match the archived isothermal pressure bracket")
        require(np.isfinite([p, t, rho, c]).all() and min(p, t, rho, c) > 0 and
                close(p, rho * config.DRY_AIR_GAS_CONSTANT * t) and
                close(rho * c**2, config.HEAT_CAPACITY_RATIO * p), "Invalid dry-air reference")
        print(f"  At {altitude:g} m: T={t:.6f} K, p0={p:.6f} Pa, rho0={rho:.9f} kg/m^3, c0={c:.6f} m/s")
        return ref

    atmosphere = check("03 Reference atmosphere", reference_atmosphere)
    ambient = atmosphere["pressure_pa"]

    def physical_scales():
        scales = model.reference_scales(atmosphere, metadata)
        require(all(np.isfinite(value) and value > 0 for value in scales.values()),
                "Model scales must be finite and positive")
        speed, length, time, pressure, distance, coefficient = (scales[key] for key in (
            "aircraft_speed_m_s", "aircraft_length_m", "time_s", "pressure_pa",
            "distance_m", "nonlinear_coefficient",
        ))
        require(close(speed / atmosphere["sound_speed_m_s"], metadata["mach"]) and
                close(speed * time, length) and close(coefficient * pressure * distance / time, 1) and
                close(coefficient, atmosphere["nonlinearity"] /
                      (config.HEAT_CAPACITY_RATIO * ambient * atmosphere["sound_speed_m_s"])),
                "Mach, axial/time or acoustic coefficient scale identity failed")
        print(f"  L={length:.6f} m, U={speed:.6f} m/s, T*={time:.9f} s, "
              f"P*={pressure:.6f} Pa, S*={distance:.6f} m")
        print(f"  beta={atmosphere['nonlinearity']:g}, A={coefficient:.8g} s/(Pa m), "
              f"D_eff={config.VISCOSITY * time**2 / distance:.8g} s^2/m at nu={config.VISCOSITY:g}")
        return scales

    scales = check("04 Physical scales and unit identities", physical_scales)
    speed = scales["aircraft_speed_m_s"]

    def coordinates():
        times = {}
        for angle, (x, _) in original.items():
            time = model.axial_to_retarded_time(x, origin, speed)
            require(close(time[0], 0) and (np.diff(time) > 0).all() and
                    close(np.diff(time), np.diff(x) / speed) and
                    close(model.retarded_time_to_axial(time, origin, speed), x),
                    f"Roll {angle:+g}: aft-positive coordinate map failed")
            print(f"  Roll {angle:+g}: X={x[0]:.6f} to {x[-1]:.6f} m maps to {time[-1]:.6f} s")
            times[angle] = time
        print("  Model assumption: frozen axial cut in steady still air.")
        return times

    times = check("05 Coordinate transformation", coordinates)

    def pressures():
        values = {}
        for angle, (_, ratio) in original.items():
            pressure = model.pressure_from_ratio(ratio, ambient)
            require(close(model.pressure_ratio(pressure, ambient), ratio) and
                    np.array_equal(np.sign(pressure), np.sign(ratio)) and
                    close(pressure, ratio * ambient), f"Roll {angle:+g}: pressure scaling failed")
            print(f"  Roll {angle:+g}: {pressure.min():.6f} to {pressure.max():.6f} Pa")
            values[angle] = pressure
        print("  Model assumption: standard cruise pressure is the homogeneous reference.")
        return values

    pressure_values = check("06 Pressure scaling and inverse", pressures)

    def nondimensional_samples():
        samples = {}
        distance = np.array([0, 0.25, 1]) * scales["distance_m"]
        for angle, time in times.items():
            pressure = pressure_values[angle]
            x, u, propagation = model.nondimensionalize(time, pressure, distance, scales)
            inverse = model.dimensionalize(x, u, propagation, scales)
            require(all(close(result, expected) for result, expected in zip(inverse, (time, pressure, distance)))
                    and close(propagation, [0, 0.25, 1])
                    and close(x, (original[angle][0] - origin) / scales["aircraft_length_m"])
                    and close(u, original[angle][1] / config.REFERENCE_PRESSURE_RATIO),
                    f"Roll {angle:+g}: scale or round trip failed")
            samples[angle] = x, u
        print(f"  Common pressure, time and distance scales checked for {len(samples)} rolls")
        return samples

    samples = check("07 Nondimensionalization round trips", nondimensional_samples)

    def checked_grid():
        grid = model.uniform_grid(config.GRID_INTERVALS)
        spacing = (config.DOMAIN[1] - config.DOMAIN[0]) / config.GRID_INTERVALS
        require(grid.size == config.GRID_INTERVALS + 1 and close(grid[[0, -1]], config.DOMAIN)
                and close(np.diff(grid), spacing), "Grid does not have the selected uniform spacing")
        print(f"  {grid.size} nodes on [{grid[0]:g}, {grid[-1]:g}], delta xi={spacing:.9g}")
        return grid

    grid = check("08 Uniform grid", checked_grid)

    def initial_conditions():
        values = {angle: model.initial_condition(grid, x, u) for angle, (x, u) in samples.items()}
        for angle, (x, _) in samples.items():
            require((np.diff(grid) > 0).all() and (np.diff(x) > 0).all() and
                    np.isfinite(values[angle]).all() and values[angle].shape == grid.shape,
                    f"Roll {angle:+g}: invalid initial arrays")
        print(f"  {len(values)} finite initial conditions on increasing grids")
        return values

    conditions = check("09 Ordered finite initial data", initial_conditions)

    def interpolation():
        errors = {}
        squared_pressure_scale = scales["pressure_pa"]**2 * scales["time_s"]
        require(close(model.waveform_metrics(np.array([0.0, 2.0]), np.array([0.0, 3.0])),
                      [3.0, 0.0, 6.0]), "Waveform metric disagrees with an exact linear ramp")
        for angle, (x, u) in samples.items():
            require(close(model.initial_condition(x, x, u), u), f"Roll {angle:+g}: sample knots changed")
            knots = np.r_[x[0] - config.END_RAMP_WIDTH, x, x[-1] + config.END_RAMP_WIDTH]
            knot_values = np.r_[0.0, u, 0.0]
            indices = np.clip(np.searchsorted(knots, grid) - 1, 0, knots.size - 2)
            lower = np.minimum(knot_values[indices], knot_values[indices + 1])
            upper = np.maximum(knot_values[indices], knot_values[indices + 1])
            values = conditions[angle]
            require(np.all((lower - tolerance <= values) & (values <= upper + tolerance)),
                    f"Roll {angle:+g}: interpolation overshot a local bracket")
            reference = model.waveform_metrics(x, u)
            ramp_change = model.waveform_metrics(knots, knot_values)[2] / reference[2] - 1
            relative_errors = []
            for count in config.GRID_CANDIDATES:
                candidate = model.uniform_grid(count)
                candidate_u = model.initial_condition(candidate, x, u)
                relative_errors.append(model.waveform_metrics(candidate, candidate_u) / reference - 1)
            errors[angle] = np.array(relative_errors)
            selected = model.waveform_metrics(grid, values) / reference - 1
            print(f"  Roll {angle:+g}: peak changes {100 * selected[0]:+.4f}% / {100 * selected[1]:+.4f}%, "
                  f"squared integral {reference[2] * squared_pressure_scale:.6f} Pa^2 s, "
                  f"change {100 * selected[2]:+.4f}%, "
                  f"ramp alone {100 * ramp_change:+.3g}%")
            require(np.max(np.abs(selected[:2])) <= config.PEAK_ERROR_LIMIT and
                    abs(selected[2]) <= config.SQUARED_INTEGRAL_ERROR_LIMIT,
                    f"Roll {angle:+g}: default grid exceeds the interpolation budget")
        return errors

    errors = check("10 Interpolation accuracy and no overshoot", interpolation)
    max_speed = max(np.max(np.abs(amplitude)) for _, amplitude in samples.values())

    def padding():
        drift = max_speed * config.MAX_PROPAGATION
        spread = 6 * np.sqrt(2 * max(config.VISCOSITY_RANGE) * config.MAX_PROPAGATION)
        for angle, (x, _) in samples.items():
            left = x[0] - config.END_RAMP_WIDTH
            right = x[-1] + config.END_RAMP_WIDTH
            zero_region = (grid <= left) | (grid >= right)
            margin = min(left - grid[0], grid[-1] - right)
            require(margin >= drift + spread and np.all(conditions[angle][zero_region] == 0),
                    f"Roll {angle:+g}: initial zero padding is insufficient or nonzero")
            print(f"  Roll {angle:+g}: minimum padding {margin:.6f}; screening margin {drift + spread:.6f}")

    check("11 Boundary compatibility and initial padding", padding)

    def stability():
        spacing = grid[1] - grid[0]
        nu = config.VISCOSITY
        adv, diff, combined = model.propagation_step(spacing, max_speed, nu)
        courant = combined * max_speed / spacing
        diffusion_number = combined * nu / spacing**2
        require(0 < combined < min(adv, diff) and close(adv * max_speed / spacing, 1) and
                close(diff * nu / spacing**2, 0.5) and
                close(courant + 2 * diffusion_number, config.STEP_SAFETY) and
                close(model.propagation_step(spacing, max_speed, 0)[2], config.STEP_SAFETY * adv) and
                close(model.propagation_step(spacing, 0, nu)[2], config.STEP_SAFETY * diff),
                "Combined or pure-term step limit disagrees with the derived bound")
        print(f"  Delta sigma: advection={adv:.8g}, diffusion={diff:.8g}, combined={combined:.8g}")
        print(f"  C={courant:.6f}, r={diffusion_number:.6f}, C+2r={courant + 2*diffusion_number:.6f}, "
              f"dimensional step={combined * scales['distance_m']:.6f} m")

    check("12 Stability step estimates", stability)
    check("13 Diagnostic figures", lambda: make_figures(config, origin, scales, original,
                                                       pressure_values, grid, conditions, errors))


def make_figures(config, origin, scales, original, pressures, grid, conditions, errors):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axis = plt.subplots(figsize=(9, 4.8), layout="constrained")
    axis.plot(origin + grid * scales["aircraft_length_m"], conditions[0] * scales["pressure_pa"],
              label="Uniform-grid input")
    axis.scatter(original[0][0], pressures[0], s=10, facecolors="none", edgecolors="C1",
                 linewidths=0.7, label="Original sample locations")
    axis.set(title="LM1021 under-track initial condition", xlabel="NASA axial X (m)",
             ylabel="Pressure perturbation (Pa, reference atmosphere)",
             xlim=(original[0][0][0] - 10, original[0][0][-1] + 10))
    axis.legend()
    axis.grid(alpha=0.2)
    save_figure(plt, fig, "phase1_initial_condition.png")

    fig, axis = plt.subplots(figsize=(9, 4.8), layout="constrained")
    for angle, style in zip(config.ROLL_ANGLES_DEG, ("-", "-", "--")):
        axis.plot(grid, conditions[angle], linestyle=style, label=f"{angle:+g}°" if angle else "0°")
    axis.set(title="LM1021 initial waveforms on the padded domain",
             xlabel="Waveform coordinate ξ (dimensionless)",
             ylabel="Pressure amplitude u (dimensionless)")
    axis.legend(title="Roll")
    axis.grid(alpha=0.2)
    save_figure(plt, fig, "phase1_nondimensional_waveform.png")

    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    fig.suptitle("Initial waveform sensitivity to uniform-grid sampling")
    for index, (axis, title) in enumerate(zip(axes, ("Positive peak", "Negative peak magnitude",
                                                    "Integrated squared pressure"))):
        for angle, style in zip(config.ROLL_ANGLES_DEG, ("-", "-", "--")):
            axis.plot(config.GRID_CANDIDATES, 100 * errors[angle][:, index], "o",
                      linestyle=style, markersize=3, label=f"{angle:+g}°" if angle else "0°")
        axis.axhline(0, color="0.5", lw=0.7)
        axis.axvline(config.GRID_INTERVALS, color="0.6", lw=0.8, linestyle=":")
        axis.set(title=title, xlabel="Uniform intervals", xscale="log")
        axis.set_xticks(config.GRID_CANDIDATES, [f"{value}" for value in config.GRID_CANDIDATES])
        axis.grid(alpha=0.2)
    axes[0].set_ylabel("Change from original sample interpolant (%)")
    axes[-1].legend(title="Roll")
    save_figure(plt, fig, "phase1_grid_resolution.png")


def main():
    passed = 0

    def check(label, action):
        nonlocal passed
        try:
            result = action()
        except Exception as error:
            raise RuntimeError(f"{label}: {error}") from error
        passed += 1
        print(f"PASS {label}")
        return result

    try:
        run_checks(check)
    except Exception as error:
        print(f"FAIL {error}")
        print(f"Phase 1 validation: {passed}/13 passed. Later checks did not run.")
        return 1
    print("Phase 1 validation: 13/13 passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
