"""Independent exact solutions and error norms for acoustic Burgers."""

from time import perf_counter

import numpy as np

from src.solver import solve


def traveling_shock(x, sigma, viscosity):
    left, right = -0.2, 0.8
    speed = -(left + right) / 2
    return (left + right) / 2 + (right - left) / 2 * np.tanh(
        (right - left) * (x - speed * sigma) / (4 * viscosity)
    )


def periodic_exact(x, sigma, viscosity):
    amplitude = 0.55 * np.exp(-viscosity * sigma)
    return -2 * viscosity * amplitude * np.sin(x) / (1 + amplitude * np.cos(x))


def error_norms(grid, numerical, reference, periodic=False):
    spacing = grid[1] - grid[0]
    weights = np.full(grid.size, spacing)
    if not periodic:
        weights[[0, -1]] *= 0.5
    error = numerical - reference
    l2 = np.sqrt(np.sum(weights * error**2))
    return dict(l1=np.sum(weights * np.abs(error)), l2=l2,
                relative_l2=l2 / np.sqrt(np.sum(weights * reference**2)),
                linf=np.max(np.abs(error)))


def timed_solve(*args, **kwargs):
    start = perf_counter()
    locations, values, diagnostics = solve(*args, **kwargs)
    return locations, values, {**diagnostics, "seconds": perf_counter() - start}


def exact_case(case, nodes):
    if case == "Cole-Hopf":
        return np.linspace(0, 2 * np.pi, nodes, endpoint=False), 1.0, 0.08, periodic_exact, "periodic"
    if case == "Traveling shock":
        grid = np.linspace(-3, 3, nodes)
        return grid, 0.6, 0.05, traveling_shock, lambda s: traveling_shock(grid[[0, -1]], s, 0.05)
    raise ValueError(f"Unknown analytical case {case}")


def verify(quick=False):
    summaries, profiles = [], []
    for case, nodes in (("Cole-Hopf", 160 if quick else 640),
                        ("Traveling shock", 401 if quick else 1201)):
        grid, final, nu, exact, boundary = exact_case(case, nodes)
        _, states, stats = timed_solve(exact(grid, 0, nu), grid, nu, final, boundary)
        reference = exact(grid, final, nu)
        numerical = states[-1]
        errors = error_norms(grid, numerical, reference, boundary == "periodic")
        summaries.append(dict(case=case, nodes=nodes, h=grid[1]-grid[0], viscosity=nu, sigma=final,
                              **errors, scaled_linf=errors["linf"]/np.ptp(reference), **stats))
        profiles.extend(dict(case=case, xi=x, numerical=u, exact=v, error=u-v)
                        for x, u, v in zip(grid, numerical, reference))
    return summaries, profiles
