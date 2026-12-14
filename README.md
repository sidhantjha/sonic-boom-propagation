# LM1021 sonic boom propagation

AE 370 Aerospace Numerical Methods · Group Project 2

An independently implemented conservative Rusanov–SSPRK2 solver propagates archived NASA LM1021 pressure signatures using a homogeneous viscous Burgers model. At the final model plane, the D32 source modification reduced peak-to-peak pressure from **118.336 to 111.728 Pa (5.584%)**. D21 reduced all four bulk metrics, with a 5.245% reduction in peak-to-peak pressure. The finalists are close relative to their successive-grid changes.

## Reproduce in PowerShell

```powershell
conda create -n sonic_boom python=3.11
conda run -n sonic_boom python -m pip install -r requirements.txt
conda run -n sonic_boom python run_all.py
conda run -n sonic_boom python run_all.py --check
```

Create the environment only if needed. Use `python run_all.py --force` in that environment for a fresh rebuild without cached integrations. The default command reuses verified outputs and regenerates stale or missing studies.

| Path | Purpose |
| --- | --- |
| `data/` | Original NASA files, provenance and SHA-256 hashes |
| `src/`, `config.py` | Loaders, scaling, interpolation and independent solver |
| `studies/`, `check_*.py` | Verification, grid studies, optimization, figures and validation |
| `run_all.py` | Complete build and validation entry point |
| [Project reference](docs/PROJECT.md) | Derivations, engineering results, report guidance and rubric evidence |
| [Teammate handoff](docs/TEAM_HANDOFF.md) | Course assignment, review logs, report draft and portable Agent 1/2 prompts |
| [Results index](results/README.md) | Figures, data arrays, tables, manifests and [machine-readable summary](results/tables/summary.csv) |

The reported pressures apply to a prescribed homogeneous model path. The waveform modifications are idealized, and effective viscosity is uncalibrated. Ground-level predictions, loudness and aircraft geometry changes are outside the study. Unresolved fronts and the low-viscosity case remain supplementary diagnostics.
