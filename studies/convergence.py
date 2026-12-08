"""Separate spatial PDE convergence from fixed-grid propagation-step convergence."""

import numpy as np

from src.model import propagation_step
from studies.verification import error_norms, exact_case, timed_solve


NORMS = ("l1", "l2", "relative_l2", "linf")


def add_orders(rows, scale):
    for index, row in enumerate(rows):
        for norm in NORMS:
            row[f"{norm}_order"] = ""
            if index:
                coarse = rows[index - 1]
                row[f"{norm}_order"] = np.log(coarse[norm] / row[norm]) / np.log(coarse[scale] / row[scale])


def slopes(rows, scale):
    """Regression over the four finest tested levels."""
    last = rows[-4:]
    return {norm: np.polyfit(np.log([r[scale] for r in last]), np.log([r[norm] for r in last]), 1)[0]
            for norm in NORMS}


def spatial_study():
    results = []
    for case in ("Cole-Hopf", "Traveling shock"):
        rows = []
        for intervals in (48, 96, 192, 384, 768):
            nodes = intervals if case == "Cole-Hopf" else intervals + 1
            x, final, nu, exact, bc = exact_case(case, nodes)
            initial = exact(x, 0, nu)
            h = x[1] - x[0]
            cap = propagation_step(h, np.max(np.abs(initial)), nu)[2] / 2
            _, coarse_step, coarse_stats = timed_solve(initial, x, nu, final, bc, max_step=cap)
            _, fine_step, stats = timed_solve(initial, x, nu, final, bc, max_step=cap/2)
            errors = error_norms(x, fine_step[-1], exact(x, final, nu), bc == "periodic")
            time_difference = error_norms(x, coarse_step[-1], fine_step[-1], bc == "periodic")
            rows.append(dict(case=case, nodes=nodes, h=h, sigma=final, viscosity=nu, step_cap=cap/2,
                             **errors, time_check_l2=time_difference["l2"],
                             time_check_fraction=max(time_difference[norm]/errors[norm]
                                                     for norm in ("l1", "l2", "linf")),
                             time_check_steps=coarse_stats["steps"],
                             time_check_seconds=coarse_stats["seconds"],
                             time_check_stability=coarse_stats["max_stability"], **stats))
        add_orders(rows, "h")
        results.extend(rows)
    return results


def temporal_study():
    x, final, nu, exact, bc = exact_case("Cole-Hopf", 48)
    h = x[1] - x[0]
    initial = exact(x, 0, nu)
    speed = np.max(np.abs(initial))
    step_sizes = [2.0**-power for power in range(4, 9)]
    reference_step = 2.0**-13
    _, reference, reference_stats = timed_solve(initial, x, nu, final, bc, max_step=reference_step,
                                                wave_speed_bound=speed)
    _, crosscheck, crosscheck_stats = timed_solve(initial, x, nu, final, bc, max_step=reference_step*2,
                                                  wave_speed_bound=speed)
    reference_delta = error_norms(x, crosscheck[-1], reference[-1], True)
    pde_error = error_norms(x, reference[-1], exact(x, final, nu), True)["l2"]
    rows = []
    for step in step_sizes:
        _, states, stats = timed_solve(initial, x, nu, final, bc, max_step=step, wave_speed_bound=speed)
        errors = error_norms(x, states[-1], reference[-1], True)
        rows.append(dict(nodes=x.size, h=h, viscosity=nu, sigma=final, wave_speed_bound=speed, k=step,
                         **errors, reference_step=reference_step, reference_check_l2=reference_delta["l2"],
                         reference_check_fraction=max(reference_delta[norm]/errors[norm]
                                                      for norm in ("l1", "l2", "linf")),
                         reference_pde_l2=pde_error, **stats))
    add_orders(rows, "k")
    references = [dict(k=reference_step, **reference_stats), dict(k=reference_step*2, **crosscheck_stats)]
    return rows, references
