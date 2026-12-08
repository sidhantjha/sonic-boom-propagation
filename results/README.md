# Generated results

The [technical reference](../docs/PROJECT.md) explains the equations, numerical checks and engineering interpretation. Run `python run_all.py` from the repository root to regenerate missing or stale products. Use `--check` to verify the saved set.

## Essential report figures

| Result | PDF | PNG |
| --- | --- | --- |
| Exact solutions and pointwise errors | [PDF](figures/phase3_analytical_verification.pdf) | [PNG](figures/phase3_analytical_verification.png) |
| Independent spatial convergence | [PDF](figures/phase3_spatial_convergence.pdf) | [PNG](figures/phase3_spatial_convergence.png) |
| Fixed-grid propagation-step convergence | [PDF](figures/phase3_temporal_convergence.pdf) | [PNG](figures/phase3_temporal_convergence.png) |
| Baseline roll waveforms through the four saved planes | [PDF](figures/phase4_waveforms.pdf) | [PNG](figures/phase4_waveforms.png) |
| One-factor shape, spacing, viscosity and distance screening | [PDF](figures/phase5_sensitivity.pdf) | [PNG](figures/phase5_sensitivity.png) |
| Original and D32 waveforms | [PDF](figures/phase5_optimized_propagation.pdf) | [PNG](figures/phase5_optimized_propagation.png) |
| Finalist grid changes and reduction allowances | [PDF](figures/phase5_optimization_verification.pdf) | [PNG](figures/phase5_optimization_verification.png) |

## Supplementary figures

| Result | PDF | PNG |
| --- | --- | --- |
| Original under-track CFD cut | [PDF](figures/phase0_undertrack_signature.pdf) | [PNG](figures/phase0_undertrack_signature.png) |
| NASA source cuts by roll | [PDF](figures/phase0_roll_signatures.pdf) | [PNG](figures/phase0_roll_signatures.png) |
| Archived atmosphere inputs | [PDF](figures/phase0_atmospheric_profiles.pdf) | [PNG](figures/phase0_atmospheric_profiles.png) |
| Dimensional original and interpolated source | [PDF](figures/phase1_initial_condition.pdf) | [PNG](figures/phase1_initial_condition.png) |
| Normalized model initial data | [PDF](figures/phase1_nondimensional_waveform.pdf) | [PNG](figures/phase1_nondimensional_waveform.png) |
| Initial sampling sensitivity | [PDF](figures/phase1_grid_resolution.pdf) | [PNG](figures/phase1_grid_resolution.png) |
| Solver shock regression | [PDF](figures/phase2_traveling_shock.pdf) | [PNG](figures/phase2_traveling_shock.png) |
| Solver periodic regression | [PDF](figures/phase2_periodic_exact.pdf) | [PNG](figures/phase2_periodic_exact.png) |
| Periodic conservation and decay | [PDF](figures/phase2_conservation.pdf) | [PNG](figures/phase2_conservation.png) |
| LM1021 baseline and low-viscosity bulk refinement | [PDF](figures/phase3_grid_independence.pdf) | [PNG](figures/phase3_grid_independence.png) |
| Unresolved front gradients and widths | [PDF](figures/phase3_shock_resolution.pdf) | [PNG](figures/phase3_shock_resolution.png) |
| Estimated Rusanov-to-model viscosity ratio | [PDF](figures/phase3_numerical_dissipation.pdf) | [PNG](figures/phase3_numerical_dissipation.png) |
| Aligned domain enlargement | [PDF](figures/phase3_boundary_independence.pdf) | [PNG](figures/phase3_boundary_independence.png) |
| Baseline bulk metrics versus distance | [PDF](figures/phase4_bulk_metrics.pdf) | [PNG](figures/phase4_bulk_metrics.png) |
| Constrained source shaping families | [PDF](figures/phase5_waveform_families.pdf) | [PNG](figures/phase5_waveform_families.png) |
| Feasibility and coarse-grid objective landscape | [PDF](figures/phase5_optimization_landscape.pdf) | [PNG](figures/phase5_optimization_landscape.png) |
| Search history and refined finalist ranking | [PDF](figures/phase5_optimization_history.pdf) | [PNG](figures/phase5_optimization_history.png) |
| Dimensional final metric comparison | [PDF](figures/phase5_metric_comparison.pdf) | [PNG](figures/phase5_metric_comparison.png) |

## Numerical tables and arrays

| Output | Contents |
| --- | --- |
| [summary.csv](tables/summary.csv) | Independently reconstructed convergence orders, final pressure values, mitigation percentages and grid changes |
| [Analytical errors](tables/phase3_analytical_errors.csv), [profiles](tables/phase3_analytical_profiles.csv) | Exact and computed verification profiles, error norms and step counts |
| [Spatial convergence](tables/phase3_spatial_convergence.csv), [temporal convergence](tables/phase3_temporal_convergence.csv), [temporal references](tables/phase3_temporal_references.csv) | Independent refinements and fitted-order inputs |
| [Grid resolution](tables/phase3_grid_resolution.csv), [boundary metrics](tables/phase3_boundary_independence.csv), [boundary profiles](tables/phase3_boundary_profiles.csv) | Baseline and low-viscosity qualification and same-spacing domain cross-check |
| [Aircraft metrics](tables/phase4_metrics.csv), [aircraft waveforms](tables/phase4_waveforms.npz) | Baseline roll pressures and refinement metrics at each plane. The archive keys include `roll_deg`, `sigma`, `xi`, `retarded_time_s` and `pressure_pa` with roll, plane and node axes. |
| [Designs](tables/phase5_designs.csv), [source knots](tables/phase5_source_knots.csv) | All 75 parameter sets, continuous feasibility, initial metrics, source knots and search objectives |
| [Propagation](tables/phase5_propagation.csv), [sensitivity](tables/phase5_sensitivity.csv) | Bulk metrics and diagnostic front quantities with run settings and exploratory or qualified status |
| [Verification](tables/phase5_verification.csv), [boundary](tables/phase5_boundary.csv) | Each finalist's fine-grid comparison, successive-grid allowance, and boundary checks |
| [Optimization waveforms](tables/phase5_waveforms.npz) | Keys include `sigma`, `tau_<nodes>`, `pressure_<design>_<nodes>` and `source_<design>`. Pressures use plane-by-node arrays. Source arrays contain time and pressure rows. |
| [Phase 3 manifest](tables/phase3_manifest.json), [Phase 4 manifest](tables/phase4_manifest.json), [Phase 5 manifest](tables/phase5_manifest.json), [project manifest](tables/project_manifest.json) | Explicit dependency hashes, generated artifact hashes and phase metadata |

Front diagnostics and the unresolved viscosity 0.0001 configuration are supplementary. The baseline and finalist bulk comparisons support the engineering conclusions.
