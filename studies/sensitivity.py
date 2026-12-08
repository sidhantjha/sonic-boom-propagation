"""One-factor LM1021 study and cached integrations with the verified solver."""

from hashlib import sha256
import json
from math import ceil

import numpy as np

import config
from src import model
from studies.grid_resolution import BULK, PLANES, metrics
from studies.optimization import BASELINE, GAINS, SPACING, integrals
from studies.verification import timed_solve


VISCOSITIES = (0.0015, 0.002)
REPRESENTATIVE_VISCOSITY = VISCOSITIES[-1]


def cases():
    yield "Original", BASELINE, config.VISCOSITY
    for family, levels in (("Compression", GAINS), ("Expansion", GAINS), ("Spacing", SPACING)):
        for value in (levels[0], levels[-1]):
            values = [0.0, 0.0, 0.0]
            values[("Compression", "Expansion", "Spacing").index(family)] = value
            yield family, tuple(values), config.VISCOSITY
    for nu in VISCOSITIES:
        yield "Viscosity", BASELINE, nu


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def integrate(x, u, nodes, nu, *, cache, provenance, extension=0):
    width = config.DOMAIN[1] - config.DOMAIN[0]
    h = width/(nodes-1)
    grid = model.uniform_grid(nodes-1 + 2*extension,
                              (config.DOMAIN[0]-h*extension, config.DOMAIN[1]+h*extension))
    initial = np.interp(grid, x, u, left=0.0, right=0.0)
    key = sha256(json.dumps([provenance, nodes, nu, extension], sort_keys=True).encode())
    key.update(np.stack((x, u)).tobytes())
    key = key.hexdigest()
    path = cache / f"{key}.npz"
    checksum = path.with_suffix(".sha256")
    if checksum.is_file() and path.is_file() and checksum.read_text(encoding="ascii") == digest(path):
        with np.load(path) as data:
            states = data["states"]
            stats = json.loads(data["stats"].item())
        if (states.shape == (len(PLANES), grid.size) and np.isfinite(states).all()
                and np.array_equal(states[0], initial)):
            return grid, states, stats

    bound = model.propagation_step(h, np.max(np.abs(initial)), nu)[2]
    estimated_steps = sum(ceil(delta/bound) + 1 for delta in np.diff(PLANES))
    if nodes >= 16385:
        print(f"  {grid.size:,} nodes, ν={nu:g}: up to {estimated_steps:,} steps, "
              f"{estimated_steps*grid.size/1e9:.3f} billion node-steps", flush=True)
    locations, states, stats = timed_solve(initial, grid, nu, PLANES[-1], output_locations=PLANES)
    if not np.array_equal(locations, PLANES):
        raise ValueError("Solver returned unexpected output planes")
    stats["estimated_steps"] = estimated_steps
    if nodes >= 16385:
        cache.mkdir(exist_ok=True)
        temporary = path.with_suffix(".tmp")
        with temporary.open("wb") as stream:
            np.savez_compressed(stream, states=states, stats=json.dumps(stats))
        temporary.replace(path)
        checksum.write_text(digest(path), encoding="ascii")
        print(f"    completed {stats['steps']:,} steps in {stats['seconds']:.1f} s", flush=True)
    return grid, states, stats


def summarize(grid, states, scales, stats):
    edge = (grid <= grid[0]+0.5) | (grid >= grid[-1]-0.5)
    rows = []
    for sigma, u in zip(PLANES, states):
        rows.append(dict(sigma=sigma, distance_m=sigma*scales["distance_m"],
                         **metrics(grid, u, scales), signed_integral=np.trapezoid(u, grid),
                         edge_ratio=np.max(np.abs(u[edge]))/np.max(np.abs(u)), **stats))
    return rows


def sampled_errors(grid, u, source):
    m0, e0, _ = integrals(*source)
    mass, energy, _ = integrals(grid, u)
    return abs(energy/e0-1), abs(mass-m0)/np.trapezoid(np.abs(source[1]), source[0])


def bulk_gap(coarse, fine):
    return max(abs(a[key]/b[key]-1) for a, b in zip(coarse[1:], fine[1:]) for key in BULK)
