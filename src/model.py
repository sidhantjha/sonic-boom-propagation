"""Scales, initial data, and step estimates for the homogeneous Burgers model."""

import numpy as np

import config
from src.waveforms import load_atmosphere


def reference_atmosphere(altitude_m):
    """Evaluate the workshop standard atmosphere at the requested table altitude."""
    profile = load_atmosphere(config.STANDARD_ATMOSPHERE)
    altitude, temperature, pressure = profile["tables"][
        "TEMPERATURE and PRESSURE PROFILE"
    ]["values"].T
    if not altitude[0] <= altitude_m <= altitude[-1]:
        raise ValueError(f"Reference altitude {altitude_m:g} m is outside the atmosphere table")

    temperature_k = float(np.interp(altitude_m, altitude, temperature))
    pressure_pa = float(np.exp(np.interp(altitude_m, altitude, np.log(pressure))))
    gas_constant = config.DRY_AIR_GAS_CONSTANT
    gamma = config.HEAT_CAPACITY_RATIO
    return {
        "altitude_m": altitude_m,
        "temperature_k": temperature_k,
        "pressure_pa": pressure_pa,
        "density_kg_m3": pressure_pa / (gas_constant * temperature_k),
        "sound_speed_m_s": np.sqrt(gamma * gas_constant * temperature_k),
        "nonlinearity": (gamma + 1) / 2,
    }


def reference_scales(atmosphere, metadata):
    """Use one pressure and time scale for all rolls."""
    aircraft_speed = metadata["mach"] * atmosphere["sound_speed_m_s"]
    length = metadata["starting_distance_m"] / metadata["r_over_l"]
    time = length / aircraft_speed
    pressure = config.REFERENCE_PRESSURE_RATIO * atmosphere["pressure_pa"]
    nonlinear_coefficient = atmosphere["nonlinearity"] / (
        atmosphere["density_kg_m3"] * atmosphere["sound_speed_m_s"] ** 3
    )
    distance = time / (nonlinear_coefficient * pressure)
    return {
        "aircraft_speed_m_s": aircraft_speed,
        "aircraft_length_m": length,
        "time_s": time,
        "pressure_pa": pressure,
        "distance_m": distance,
        "nonlinear_coefficient": nonlinear_coefficient,
    }


def axial_to_retarded_time(x_m, origin_m, aircraft_speed_m_s):
    """Map an aft-positive axial cut swept past a stationary point in still air."""
    return (np.asarray(x_m) - origin_m) / aircraft_speed_m_s


def retarded_time_to_axial(time_s, origin_m, aircraft_speed_m_s):
    return origin_m + np.asarray(time_s) * aircraft_speed_m_s


def pressure_from_ratio(pressure_ratio, ambient_pressure_pa):
    return np.asarray(pressure_ratio) * ambient_pressure_pa


def pressure_ratio(pressure_pa, ambient_pressure_pa):
    return np.asarray(pressure_pa) / ambient_pressure_pa


def nondimensionalize(time_s, pressure_pa, distance_m, scales):
    return (np.asarray(time_s) / scales["time_s"], np.asarray(pressure_pa) / scales["pressure_pa"],
            np.asarray(distance_m) / scales["distance_m"])


def dimensionalize(waveform_coordinate, amplitude, propagation, scales):
    return (np.asarray(waveform_coordinate) * scales["time_s"],
            np.asarray(amplitude) * scales["pressure_pa"],
            np.asarray(propagation) * scales["distance_m"])


def uniform_grid(intervals, domain=config.DOMAIN):
    if intervals < 2 or not np.isfinite(domain).all() or domain[0] >= domain[1]:
        raise ValueError("Use at least two intervals and finite, increasing domain limits")
    return np.linspace(domain[0], domain[1], intervals + 1)


def initial_condition(grid, sample_coordinate, sample_amplitude, ramp_width=config.END_RAMP_WIDTH):
    """Preserve the original sample knots and attach short linear ramps to zero."""
    x = np.asarray(sample_coordinate)
    u = np.asarray(sample_amplitude)
    if (x.ndim != 1 or x.shape != u.shape or x.size < 2 or
            not np.isfinite(x).all() or not np.isfinite(u).all() or np.any(np.diff(x) <= 0)):
        raise ValueError("Expected finite, equally sized sample arrays with increasing coordinates")
    if not np.isfinite(ramp_width) or ramp_width <= 0:
        raise ValueError("The endpoint ramp width must be positive and finite")
    return np.interp(grid, np.r_[x[0] - ramp_width, x, x[-1] + ramp_width],
                     np.r_[0.0, u, 0.0], left=0.0, right=0.0)


def propagation_step(spacing, max_speed, viscosity, safety=config.STEP_SAFETY):
    """Return separate forward Euler limits and the safe combined SSPRK2 step."""
    if (not np.isfinite([spacing, max_speed, viscosity, safety]).all() or
            spacing <= 0 or max_speed < 0 or viscosity < 0 or not 0 < safety <= 1):
        raise ValueError("Invalid grid spacing, wave speed, viscosity, or safety factor")
    advection_rate = max_speed / spacing
    diffusion_rate = 2 * viscosity / spacing**2
    return (
        1 / advection_rate if advection_rate else np.inf,
        1 / diffusion_rate if diffusion_rate else np.inf,
        safety / (advection_rate + diffusion_rate) if advection_rate + diffusion_rate else np.inf,
    )


def waveform_metrics(coordinate, amplitude):
    """Return both extrema and the exact squared integral of the linear interpolant."""
    left, right = amplitude[:-1], amplitude[1:]
    squared_integral = np.sum(np.diff(coordinate) * (left**2 + left * right + right**2)) / 3
    return np.array([amplitude.max(), amplitude.min(), squared_integral])
