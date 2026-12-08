"""Selective LM1021 grid refinement and aligned-domain comparison."""

import math

import numpy as np

import config
from src import model, waveforms
from studies.verification import error_norms, timed_solve


PLANES = (0.0, 0.25, 0.5, 1.0)
PILOT_GRIDS = (1024, 2048, 4096, 8192)
REFINED_GRIDS = (16384, 32768)
BULK_LIMIT = 0.01
FRONT_LIMIT = 0.05
BULK = ("positive_pa", "negative_pa", "peak_to_peak_pa", "squared_pa2_s")
FRONT = ("max_gradient_pa_per_s", "front_width_s")


def metrics(grid, u, scales):
    peak, trough, squared = model.waveform_metrics(grid, u)
    slopes = np.diff(u) / np.diff(grid)
    pressure, time = scales["pressure_pa"], scales["time_s"]
    return dict(positive_pa=peak*pressure, negative_pa=-trough*pressure,
                peak_to_peak_pa=(peak-trough)*pressure, squared_pa2_s=squared*pressure**2*time,
                max_gradient_pa_per_s=np.max(np.abs(slopes))*pressure/time,
                front_width_s=(peak-trough)/np.max(slopes)*time)


def relative_change(previous, current, keys):
    return max(abs(previous[key] / current[key] - 1) for key in keys)


def aircraft_study():
    signatures, metadata = waveforms.load_pressure_signatures()
    raw_x, dp_over_p = waveforms.select_signature(signatures, metadata["undertrack_roll_deg"]).T
    atmosphere = model.reference_atmosphere(metadata["cruise_altitude_m"])
    scales = model.reference_scales(atmosphere, metadata)
    source_x, source_u, _ = model.nondimensionalize(
        model.axial_to_retarded_time(raw_x, raw_x[0], scales["aircraft_speed_m_s"]),
        model.pressure_from_ratio(dp_over_p, atmosphere["pressure_pa"]), 0, scales,
    )
    source_metrics = metrics(source_x, source_u, scales)
    max_speed = np.max(np.abs(source_u))
    width = config.DOMAIN[1] - config.DOMAIN[0]
    grid_rows, boundary_rows, profiles = [], [], []

    def run(case, grid, nu):
        h = grid[1] - grid[0]
        step = model.propagation_step(h, max_speed, nu)[2]
        estimated_steps = sum(math.ceil(delta/step) + 1 for delta in np.diff(PLANES))
        print(f"  {case}, {grid.size:,} nodes: at most about {estimated_steps:,} steps, "
              f"{estimated_steps*grid.size/1e6:.1f} million node-steps", flush=True)
        initial = model.initial_condition(grid, source_x, source_u)
        _, states, stats = timed_solve(initial, grid, nu, PLANES[-1], output_locations=PLANES)
        print(f"    {stats['steps']:,} steps in {stats['seconds']:.2f} s", flush=True)
        return states, dict(estimated_steps=estimated_steps, **stats)

    for case, nu in (("Baseline", config.VISCOSITY), ("Low viscosity", config.VISCOSITY_RANGE[0])):
        previous = None
        for intervals in (*PILOT_GRIDS, *REFINED_GRIDS):
            grid = model.uniform_grid(intervals)
            states, stats = run(case, grid, nu)
            rows = []
            for index, (sigma, u) in enumerate(zip(PLANES, states)):
                values = metrics(grid, u, scales)
                row = dict(case=case, viscosity=nu, nodes=grid.size, h=width/intervals, sigma=sigma,
                           **values, initial_source_bulk_change="", successive_bulk_change="",
                           successive_front_change="", successive_l2="", successive_relative_l2="",
                           viscosity_ratio_initial=max_speed*width/intervals/(2*nu),
                           viscosity_ratio_plane=np.max(np.abs(u))*width/intervals/(2*nu), **stats)
                if sigma == 0:
                    row["initial_source_bulk_change"] = relative_change(values, source_metrics, BULK)
                if previous is not None:
                    old_grid, old_states, old_metrics = previous
                    interpolated = np.interp(grid, old_grid, old_states[index])
                    gap = error_norms(grid, interpolated, u)
                    row.update(successive_bulk_change=relative_change(old_metrics[index], values, BULK),
                               successive_front_change=relative_change(old_metrics[index], values, FRONT),
                               successive_l2=gap["l2"], successive_relative_l2=gap["relative_l2"])
                rows.append(row)
            grid_rows.extend(rows)
            previous = grid, states, rows
            if intervals >= PILOT_GRIDS[-1] and all(
                r["successive_bulk_change"] < BULK_LIMIT and r["successive_front_change"] < FRONT_LIMIT
                for r in rows[1:]
            ):
                break

        # Extend each edge by one eighth of the domain, an integer number of cells.
        extension = intervals // 8
        extended = model.uniform_grid(intervals + 2*extension,
                                      (grid[0]-width/8, grid[-1]+width/8))
        common = slice(extension, extension + grid.size)
        if not np.array_equal(extended[common], grid):
            raise ValueError("Boundary comparison grids must have identical common nodes")
        enlarged_states, enlarged_stats = run(f"{case}, enlarged", extended, nu)
        for sigma, u, enlarged in zip(PLANES, states, enlarged_states):
            other = enlarged[common]
            errors = error_norms(grid, u, other)
            amplitude = np.max(np.abs(other))
            edge = (grid < grid[0]+0.5) | (grid > grid[-1]-0.5)
            boundary_rows.append(dict(case=case, nodes=grid.size, enlarged_nodes=extended.size,
                                      h=width/intervals, sigma=sigma, viscosity=nu, **errors,
                                      relative_linf=errors["linf"]/amplitude,
                                      bulk_change=relative_change(metrics(grid, u, scales),
                                                                  metrics(grid, other, scales), BULK),
                                      front_change=relative_change(metrics(grid, u, scales),
                                                                   metrics(grid, other, scales), FRONT),
                                      edge_relative_amplitude=max(np.max(np.abs(u[edge])),
                                                                  np.max(np.abs(other[edge])))/amplitude,
                                      boundary_flux_max=max(abs(u[1]), abs(u[-2])) *
                                      (nu/(width/intervals) + np.max(np.abs(u))/2) +
                                      0.25*max(abs(u[1]), abs(u[-2]))**2,
                                      **enlarged_stats))
            if sigma == PLANES[-1]:
                profiles.extend(dict(case=case, xi=x, default_u=v, enlarged_u=w, difference=v-w)
                                for x, v, w in zip(grid, u, other))
    return grid_rows, boundary_rows, profiles
