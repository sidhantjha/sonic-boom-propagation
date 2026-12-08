"""Constrained low-dimensional design search on the LM1021 source knots."""

from itertools import product

import numpy as np
from scipy.stats import spearmanr

import config
from src import model, waveforms


BASELINE = (0.0, 0.0, 0.0)
GAINS = (-0.45, -0.225, 0.0, 0.225, 0.45)
SPACING = (-0.25, 0.0, 0.25)
WINDOW = 0.13
EXACT_TOL = 1e-10
SAMPLED_TOL = 0.005
SHIFT_LIMIT = 0.12
PEAK_LIMIT = 1.25
RANGE_FLOOR = 0.85
RMS_DURATION_TOL = 0.15
SEARCH_GRIDS = (4097, 8193, 16385)
VERIFY_GRIDS = (32769, 65537)
OBJECTIVE = "peak_to_peak_pa"
PARAMETERS = ("compression", "expansion", "spacing")


def source_waveform():
    signatures, metadata = waveforms.load_pressure_signatures()
    x, ratio = waveforms.select_signature(signatures, metadata["undertrack_roll_deg"]).T
    atmosphere = model.reference_atmosphere(metadata["cruise_altitude_m"])
    scales = model.reference_scales(atmosphere, metadata)
    xi, u, _ = model.nondimensionalize(
        model.axial_to_retarded_time(x, x[0], scales["aircraft_speed_m_s"]),
        model.pressure_from_ratio(ratio, atmosphere["pressure_pa"]), 0, scales,
    )
    x = np.r_[xi[0] - config.END_RAMP_WIDTH, xi, xi[-1] + config.END_RAMP_WIDTH]
    u = np.r_[0.0, u, 0.0]
    crossings = np.flatnonzero(u[:-1] * u[1:] < 0)
    zeros = x[crossings] - u[crossings] * np.diff(x)[crossings] / np.diff(u)[crossings]
    return (np.insert(x, crossings + 1, zeros), np.insert(u, crossings + 1, 0.0)), scales


def integrals(x, u):
    """Exact signed area, squared integral, and squared-pressure centroid."""
    left, right = u[:-1], u[1:]
    h = np.diff(x)
    energy = h * (left**2 + left*right + right**2) / 3
    moment = np.sum(x[:-1]*energy + h**2*(left**2 + 2*left*right + 3*right**2)/12)
    return np.trapezoid(u, x), np.sum(energy), moment / np.sum(energy)


def shaped_waveform(source, design):
    x, u = source
    compression, expansion, spacing = design
    if design == BASELINE:
        return x, u, 0.0
    first, second = x[np.argmax(u)], x[np.argmin(u)]
    anchors = np.array([x[0], first, second, x[-1]])
    displacement = spacing * (second - first)
    moved = anchors + np.array([0, -displacement, displacement, 0])
    if np.any(np.diff(moved) <= 0):
        raise ValueError("Timing warp must be strictly increasing")
    x_new = np.interp(x, anchors, moved)
    positive = np.maximum(u, 0) * (1 + compression*np.exp(-0.5*((x-first)/WINDOW)**2))
    negative = np.maximum(-u, 0) * (1 + expansion*np.exp(-0.5*((x-second)/WINDOW)**2))
    mass, energy, centroid = integrals(x, u)
    area_pos, energy_pos, _ = integrals(x_new, positive)
    area_neg, energy_neg, _ = integrals(x_new, negative)
    slope, intercept = area_pos/area_neg, -mass/area_neg
    quadratic = energy_pos + energy_neg*slope**2
    linear = 2*energy_neg*slope*intercept
    constant = energy_neg*intercept**2 - energy
    gain_pos = (-linear + np.sqrt(linear**2 - 4*quadratic*constant))/(2*quadratic)
    gain_neg = slope*gain_pos + intercept
    if not (gain_pos > 0 and gain_neg > 0):
        raise ValueError("Incompatible signed area and squared integral targets")
    u_new = gain_pos*positive - gain_neg*negative
    shift = centroid - integrals(x_new, u_new)[2]
    return x_new + shift, u_new, shift


def constraints(source, x, u, shift):
    x0, u0 = source
    m0, e0, c0 = integrals(x0, u0)
    mass, energy, centroid = integrals(x, u)
    duration = np.ptp(x0)
    unsigned = np.trapezoid(np.abs(u0), x0)
    errors = dict(energy_error=abs(energy/e0 - 1), signed_error=abs(mass-m0)/unsigned,
                  duration_error=abs(np.ptp(x)/duration - 1), centroid_error=abs(centroid-c0)/duration)
    rms = rms_duration(x-centroid, u, energy)
    rms_error = abs(rms/rms_duration(x0-c0, u0, e0) - 1)
    feasible = (max(errors.values()) <= EXACT_TOL and abs(shift) <= SHIFT_LIMIT
                and rms_error <= RMS_DURATION_TOL
                and max(u.max()/u0.max(), u.min()/u0.min()) <= PEAK_LIMIT
                and np.ptp(u) >= RANGE_FLOOR*np.ptp(u0))
    return dict(**errors, feasible=int(feasible), shift_xi=shift, duration_xi=np.ptp(x),
                rms_duration_xi=rms, rms_duration_error=rms_error, signed_integral=mass,
                squared_integral=energy, energy_centroid=centroid)


def rms_duration(centered_x, u, energy):
    """Root second moment, using exact three-point quadrature on each segment."""
    points = np.array([0.5-np.sqrt(0.15), 0.5, 0.5+np.sqrt(0.15)])
    weights = np.array([5, 8, 5])/18
    h = np.diff(centered_x)
    x = centered_x[:-1, None] + h[:, None]*points
    values = u[:-1, None] + np.diff(u)[:, None]*points
    return np.sqrt(np.sum(h*((x*values)**2 @ weights))/energy)


def designs():
    return tuple(product(GAINS, GAINS, SPACING))


def search(evaluate, feasible):
    """Rank on two coarse grids, screen a short list, and select two finalists."""
    coarse, fine, screen = SEARCH_GRIDS
    scores = {}
    for nodes in (coarse, fine):
        scores[nodes] = {design: evaluate(design, nodes)[-1][OBJECTIVE] for design in feasible}
    order = {n: sorted(feasible, key=lambda d: (scores[n][d], d)) for n in (coarse, fine)}
    rank = float(spearmanr(list(scores[coarse].values()), list(scores[fine].values())).statistic)
    overlap = len(set(order[coarse][:6]) & set(order[fine][:6]))
    print(f"Coarse ranking Spearman rho={rank:.4f}; top-six overlap={overlap}/6.", flush=True)
    # Include both grids' leaders if the cheaper ranking has poor agreement.
    shortlisted = list(dict.fromkeys([*order[fine][:6], *order[coarse][:2], BASELINE]))
    if rank < 0.85 or overlap < 4:
        shortlisted = list(dict.fromkeys([*shortlisted, *order[fine][6:10]]))
    screened = {d: evaluate(d, screen)[-1][OBJECTIVE] for d in shortlisted}
    finalists = sorted((d for d in shortlisted if d != BASELINE), key=lambda d: (screened[d], d))[:2]
    return rank, overlap, shortlisted, finalists
