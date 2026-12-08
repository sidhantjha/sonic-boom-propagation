"""Conservative explicit solver for the nondimensional acoustic Burgers equation."""

import numpy as np

from config import ROUND_OFF_TOLERANCE, STEP_SAFETY
from src.model import propagation_step


def _residual(values, spacing, viscosity, speed, periodic):
    if periodic:
        left, right = values, np.roll(values, -1)
    else:
        left, right = values[:-1], values[1:]
    jump = right - left
    flux = -0.25 * (left**2 + right**2) - 0.5 * speed * jump
    flux -= viscosity * jump / spacing
    if periodic:
        return (np.roll(flux, 1) - flux) / spacing
    residual = np.zeros_like(values)
    residual[1:-1] = (flux[:-1] - flux[1:]) / spacing
    return residual


def _boundary_values(boundary, sigma):
    values = np.asarray(boundary(sigma) if callable(boundary) else (0.0, 0.0), dtype=float)
    if values.shape != (2,) or not np.isfinite(values).all():
        raise ValueError(f"Dirichlet boundary must give two finite values at sigma={sigma:g}")
    return values


def solve(initial, grid, viscosity, final_sigma, boundary="zero", output_locations=(),
          *, max_step=None, wave_speed_bound=None):
    """Return (locations, states, diagnostics), including the final state.

    Use boundary="zero", boundary="periodic" (grid excludes the repeated right
    endpoint), or a callable boundary(sigma) returning the two Dirichlet values.
    Outputs are sorted and unique. Input arrays are read without modification.
    max_step caps the adaptive step. wave_speed_bound optionally fixes the
    global Rusanov coefficient for a study on a fixed spatial operator.
    """
    values = np.array(initial, dtype=float, copy=True)
    grid = np.asarray(grid, dtype=float)
    if (grid.ndim != 1 or grid.size < 3 or values.shape != grid.shape or
            not np.isfinite(grid).all() or not np.isfinite(values).all()):
        raise ValueError("Use matching finite one-dimensional arrays with at least three nodes")
    differences = np.diff(grid)
    spacing = (grid[-1] - grid[0]) / (grid.size - 1)
    if (not np.isfinite(spacing) or spacing <= 0 or np.any(differences <= 0) or
            not np.allclose(differences, spacing, rtol=ROUND_OFF_TOLERANCE, atol=0)):
        raise ValueError("Grid must be strictly increasing and uniform")
    if not np.isfinite(viscosity) or viscosity < 0 or not np.isfinite(final_sigma) or final_sigma < 0:
        raise ValueError("Viscosity and final_sigma must be finite and nonnegative")
    if max_step is not None and (not np.isfinite(max_step) or max_step <= 0):
        raise ValueError("max_step must be finite and positive")
    if wave_speed_bound is not None and (
        not np.isfinite(wave_speed_bound) or wave_speed_bound < np.max(np.abs(values))
    ):
        raise ValueError("wave_speed_bound must be finite and bound the initial wave speed")
    locations = np.asarray(output_locations, dtype=float)
    if (locations.ndim != 1 or not np.isfinite(locations).all() or
            np.any((locations < 0) | (locations > final_sigma))):
        raise ValueError("Output locations must be finite and within [0, final_sigma]")
    locations = np.unique(np.append(locations, final_sigma))

    periodic = isinstance(boundary, str) and boundary == "periodic"
    if not periodic:
        if not callable(boundary) and boundary != "zero":
            raise ValueError("Use 'zero', 'periodic', or a callable Dirichlet boundary")
        endpoints = _boundary_values(boundary, 0.0)
        if not np.allclose(values[[0, -1]], endpoints, rtol=0, atol=ROUND_OFF_TOLERANCE):
            raise ValueError("Initial values must agree with the Dirichlet boundary at sigma=0")
        values[[0, -1]] = endpoints

    states = np.empty((locations.size, grid.size))
    sigma = 0.0
    steps = 0
    min_step = np.inf
    largest_step = max_stability = 0.0
    diffusion_rate = 2 * viscosity / spacing**2
    for index, target in enumerate(locations):
        while sigma < target:
            stage_one_speed = np.max(np.abs(values)) if wave_speed_bound is None else wave_speed_bound
            trial_speed = stage_one_speed
            # A future Dirichlet trace can tighten the step. Only shrink the trial step.
            while True:
                limit = propagation_step(spacing, trial_speed, viscosity)[2]
                if max_step is not None:
                    limit = min(limit, max_step)
                remaining = target - sigma
                # Split a barely oversized remainder instead of leaving a tiny last step.
                if max_step is None and limit < remaining <= 1.1 * limit:
                    limit = remaining / 2
                next_sigma = target if limit >= remaining else min(sigma + limit, target)
                if next_sigma - sigma > limit:
                    next_sigma = np.nextafter(next_sigma, sigma)
                step = next_sigma - sigma
                if step <= 0:
                    raise FloatingPointError(f"Stable step cannot advance sigma={sigma:g}")
                if not periodic:
                    endpoints = _boundary_values(boundary, next_sigma)
                speed = stage_one_speed if periodic else max(stage_one_speed, np.max(np.abs(endpoints)))
                stability = step * (speed / spacing + diffusion_rate)
                if stability <= STEP_SAFETY + 8 * np.finfo(float).eps:
                    break
                # Keep the largest trial bound so oscillating traces cannot undo a reduction.
                trial_speed = max(trial_speed, speed)

            if wave_speed_bound is not None and speed > wave_speed_bound:
                raise ValueError("wave_speed_bound does not bound the accepted Dirichlet trace")
            stage = values + step * _residual(values, spacing, viscosity, stage_one_speed, periodic)
            if not periodic:
                stage[[0, -1]] = endpoints
            if not np.isfinite(stage).all():
                raise FloatingPointError(f"Nonfinite first stage at sigma={next_sigma:g}")

            stage_two_speed = np.max(np.abs(stage)) if wave_speed_bound is None else wave_speed_bound
            stability = max(stability, step * (stage_two_speed / spacing + diffusion_rate))
            if stability > STEP_SAFETY + ROUND_OFF_TOLERANCE:
                raise FloatingPointError(f"Second-stage stability bound exceeded at sigma={next_sigma:g}")
            values = 0.5 * values + 0.5 * (
                stage + step * _residual(stage, spacing, viscosity, stage_two_speed, periodic)
            )
            if not periodic:
                values[[0, -1]] = endpoints
            if not np.isfinite(values).all():
                raise FloatingPointError(f"Nonfinite solution at sigma={next_sigma:g}")
            sigma = next_sigma
            steps += 1
            min_step = min(min_step, step)
            largest_step = max(largest_step, step)
            max_stability = max(max_stability, stability)
        states[index] = values

    diagnostics = {
        "steps": steps,
        "min_step": min_step if steps else 0.0,
        "max_step": largest_step,
        "max_stability": max_stability,
    }
    return locations, states, diagnostics
