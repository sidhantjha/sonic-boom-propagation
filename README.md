# LM1021 sonic boom propagation

AE 370 Aerospace Numerical Methods · Group Project 2

An independently implemented conservative Rusanov–SSPRK2 solver propagates archived NASA LM1021 pressure signatures using a homogeneous viscous Burgers model. At the final model plane, the D32 source modification reduced peak-to-peak pressure from **118.336 to 111.728 Pa (5.584%)**. D21 reduced all four bulk metrics, with a 5.245% reduction in peak-to-peak pressure. The finalists are close relative to their successive-grid changes.

## Final report

[Read the PDF](report/main.pdf) · [Copy the complete Overleaf source](report/overleaf/main.tex) · [Browse the modular source](report/main.tex)

The original pressure range decreased by about 43.1% over 5.186 km. The additional 5.584% reduction for D32 uses the propagated original as its reference. The 0.401 Pa gap between D32 and D21 is smaller than their combined grid changes. D21 is the choice when all four metrics must decrease.

For Overleaf, paste the standalone source into a blank project and select XeLaTeX. It includes all figures and references. To build the modular version locally, run `tectonic main.tex` from `report/`. Both bibliography databases and the style file are in that directory.

## Reproduce in PowerShell

```powershell
conda create -n sonic_boom python=3.11
conda run -n sonic_boom python -m pip install -r requirements.txt
conda run -n sonic_boom python run_all.py
conda run -n sonic_boom python run_all.py --check
conda run -n sonic_boom python check_report.py
```

The integrated build used Python 3.11.18, NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.11.2. The low viscosity diagnostic at 0.0001 does not meet the resolution criterion on the tested grids. Check the mandatory failure count and process exit status separately.

Create the environment only if needed. Use `python run_all.py --force` in that environment for a fresh rebuild without cached integrations. The default command reuses verified outputs and regenerates stale or missing studies.

| Path | Purpose |
| --- | --- |
| `data/` | Original NASA files, provenance and SHA-256 hashes |
| `src/`, `config.py` | Loaders, scaling, interpolation and independent solver |
| `studies/`, `check_*.py` | Verification, grid studies, optimization, figures and validation |
| `run_all.py` | Complete build and validation entry point |
| [Project reference](docs/PROJECT.md) | Derivations, engineering results, report guidance and rubric evidence |
| [Report checks](check_report.py) | Pressure metrics, 200 periodic cases, input validation, knot corruption and design tradeoffs |
| [Results index](results/README.md) | Figures, data arrays, tables, manifests and [machine-readable summary](results/tables/summary.csv) |

The reported pressures apply to a prescribed homogeneous model path. The waveform modifications are idealized, and effective viscosity is uncalibrated. Ground-level predictions, loudness and aircraft geometry changes are outside the study. Unresolved fronts and the low-viscosity case remain supplementary diagnostics.
