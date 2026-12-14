# Repository completion review

Handoff note: This review assesses the original `c8b4484` snapshot. The repository now also includes a local report draft under `report/`, the assignment under `docs/assignment/`, and review logs under `docs/review/`. Follow [TEAM_HANDOFF.md](TEAM_HANDOFF.md) for current work ownership and portable agent prompts. Historical statements about the missing report refer to the reviewed snapshot, not the subsequently added draft.

Reviewed December 14, 2026. Repository: https://github.com/sidhantjha/sonic-boom-propagation. Reviewed `main` at `c8b4484` (December 8, 2026). This is a status assessment, not a predicted course grade.

## Assessment

The computational investigation is substantially complete for its stated homogeneous Burgers model. The course submission is unfinished. My rough planning estimate is **90–95% of the technical investigation** and **75–85% of the complete submission**. These percentages describe remaining effort, not rubric points earned. A finished technical reference is not equivalent to the required final report.

The largest remaining tasks are to produce the LaTeX report, check the numerical-method derivation against AE 370 materials, document actual individual technical contributions and percentages, include the AI acknowledgment, and perform final submission review. There is sufficient existing numerical evidence to write the report without adding a new propagation model or optimization campaign.

## Scope and evidence reviewed

- All 105 tracked files were inventoried. The source, checking scripts, study scripts, configuration, documentation, input provenance, and result manifests were reviewed.
- Read the supplied three-page project statement, every repository Markdown document, and NASA's archived README. The 542-line `docs/PROJECT.md` is the main technical reference and includes a report outline, captions, bibliography guidance, rubric mapping, and an explicit remaining-work list.
- Rendered and visually reviewed all 25 result PDFs. Each has a corresponding PNG. Checked the 16 CSV inventories, four manifests, and the saved waveform audit.
- The Git history visible in the clone contains one commit. It establishes a published snapshot, but does not establish individual teammates' contributions. No contribution percentages can responsibly be inferred from it.
- The repository checkout was left unchanged. This review is saved outside the checkout.

## Course requirements versus NASA benchmark context

The course assignment permits the group to choose an aerospace-relevant IBVP and numerical method. It evaluates the premise, method, correct implementation, results, contributions, and reproducibility. It requires a LaTeX-generated PDF, a code link, a course-framework derivation, independently implemented advancement, spatial and temporal convergence, independent correctness evidence, simulation-parameter qualification, and meaningful individual technical contributions. It also requires an acknowledgment explaining generative AI use when applicable.

NASA's archived README describes a different, broader workshop benchmark: propagation to the ground through a realistic atmosphere including wind, ground signatures, and lateral cutoff angles. This repository deliberately adopts a simplified homogeneous model. Those NASA workshop instructions are dataset context, not additional course requirements. Ground propagation and loudness are not demonstrated here and must not be claimed. They do not need to be added merely to finish the stated course project.

## Completed work

| Area | Evidence | Assessment |
| --- | --- | --- |
| Engineering premise | Three explicit questions about propagation, source shaping, parameter sensitivity, and numerical uncertainty | Substantially complete |
| Data acquisition | Five archived NASA files, URLs, byte counts and SHA-256 hashes; 19 pressure cuts | Complete for current scope |
| Model formulation | Dimensional acoustic Burgers equation, negative nonlinear flux, retarded time, pressure and length scales, nondimensionalization, initial and boundary conditions | Substantial derivation exists; course alignment remains |
| Numerical method | Conservative global Rusanov convection, centered diffusion, handwritten two-stage SSPRK2, adaptive combined stability limit | Implemented; no external time integrator advances the solution |
| Mathematical explanation | Flux derivation, truncation orders, stability bound, artificial viscosity, cost and pseudocode | Substantial; provisional with respect to course terminology |
| Independent verification | Periodic Cole–Hopf solution and moving viscous shock; conservation, decay, sign and stage-boundary checks | Implemented with saved evidence |
| Convergence | Separate spatial and temporal studies with time-contamination and reference-sensitivity checks | Supports expected first-order space and second-order propagation-step accuracy |
| Engineering grid qualification | Baseline and finalist refinement, output-plane comparisons, padding and aligned-domain tests | Bulk metrics qualified within chosen thresholds; fronts unresolved |
| Baseline propagation | Under-track and ±30° cuts at four saved planes, fine/coarse comparisons and dimensional waveform archives | Complete for homogeneous model |
| Sensitivity | Compression, expansion, spacing, distance and effective-viscosity studies | Complete screening; some cases explicitly exploratory |
| Constrained search | 75 designs, 52 feasible; two ranking grids, screening and two refined finalists | Complete for tested discrete design space |
| Results packaging | 25 PDF/PNG pairs, 16 CSVs, two NPZ archives, four manifests, figure index and machine-readable summary | Substantial and organized |
| Reproduction tools | `run_all.py`, quick validation, forced regeneration, staged installation, dependency hashes and cached integrations | Implemented |
| Final report | No `.tex`, `.bib`, or final report PDF in the repository; existing PDFs are figures | Missing from reviewed repository |
| Contributions | Explicitly pending in the reference | Missing |
| AI acknowledgment | Instructions to disclose exist; no final report acknowledgment is present | Incomplete |

## Results already available

The L² spatial orders reconstructed from saved tables are 0.99425 for the smooth periodic case and 0.94098 for the traveling shock. The fixed-grid SSPRK2 temporal order is 2.00781. These match the scheme's intended overall orders.

At the final homogeneous model plane, about 5.186 km from initialization:

| Metric | Original | D32 | D21 |
| --- | ---: | ---: | ---: |
| Positive peak, Pa | 71.1243 | 72.0179 | 69.5558 |
| Negative magnitude, Pa | 47.2117 | 39.7098 | 42.5733 |
| Peak-to-peak, Pa | 118.3360 | 111.7277 | 112.1291 |
| Squared pressure integral, Pa²·s | 415.3913 | 419.2491 | 404.8904 |
| Peak-to-peak reduction versus propagated original | — | 5.5844% | 5.2452% |

D32 has the lowest measured peak-to-peak value among the refined finalists, but increases positive peak and squared pressure integral. D21 improves all four metrics. The 0.401 Pa difference between finalists is smaller than their combined successive-grid changes, so the evidence does not establish a confident physical ranking between them. Both show a resolved reduction relative to the original under the study's grid-allowance rule. The allowance is a numerical sensitivity measure, not a statistical confidence interval or total physical uncertainty.

The original's approximately 43.1% source-to-final attenuation must be distinguished from the additional approximately 5.6% reduction attributable to source shaping.

## Remaining work, in priority order

1. **Write and compile the final LaTeX report.** Use the existing technical reference as source material, then edit it into a concise, coherent technical argument. Include the premise, full IBVP, method derivation, independent verification, separate convergence studies, grid qualification, engineering interpretation, limitations, contributions, acknowledgments and reproduction link. The existing bibliography links still need conversion into checked citations. Select the seven recommended essential figures, with tables for baseline/finalist metrics and uncertainty.
2. **Check the method against AE 370 notes.** The assignment specifically evaluates derivation in the course framework. The reference explicitly says the lecture material was unavailable. Review the spatial operator, Taylor error, SSPRK2 derivation, combined advection/diffusion restriction, boundary treatment and cost with the actual lectures. This is an unresolved grading risk in a 22-point category, even though numerical evidence is already substantial.
3. **Document each member's actual technical contribution.** Record names, concrete work, supporting evidence and reasonable percentages. Each member must contribute meaningfully to premise, method, implementation or results. Report writing and coordination alone do not satisfy this requirement. If someone has not contributed technically, actual technical review or analysis is needed before writing the statement; do not invent history.
4. **Write the AI acknowledgment.** Explain actual use across ideation, method selection, implementation, testing, plots and writing, and how the group reviewed the work.
5. **Perform final technical and presentation review.** Check units, signs, citations, claims and figure readability. Explain exploratory versus qualified cases. Ensure the conclusions answer the three questions and keep natural attenuation separate from mitigation.
6. **Fix the strict optimization-array comparison, then finalize reproducibility and submission.** The advertised quick validation fails on this Mac because it requires exact floating-point equality for regenerated source knots. Use a carefully justified tolerance, regenerate affected provenance manifests, and rerun validation. Include the repository URL and reviewed commit in the report, verify grader access, and submit the compiled PDF. The GitHub publication task is already partly satisfied by the existing remote snapshot; update the reference's stale publication checklist accordingly.

## Unresolved findings and scope limits

- Baseline bulk pressure metrics and both finalists meet the chosen 1% successive-grid criterion. This is evidence of refinement sensitivity, not a proof that absolute error is below 1%.
- Shock gradients and equivalent widths miss the chosen 5% target, including the fine baseline comparison. Keep them qualitative unless further qualified.
- The viscosity `0.0001` case remains unresolved and is not part of the quantitative engineering comparison. Its numerical dissipation is significant.
- Effective viscosity is uncalibrated. There is no measured ground-waveform validation. Stratification, wind, spreading, reflection, molecular relaxation and loudness are outside this model.
- The pressure source is idealized and does not map to a realizable aircraft geometry. The design search establishes results within the tested lattice and finalist procedure, not a global optimum.
- The two off-track cuts are identical in the source archive, so they do not supply two independent physical examples.
- `requirements.txt` names dependencies without pinning them. Exact recorded versions are documented in the technical reference. An environment lock file would improve convenience, but is secondary to completing the report.

## Validation performed for this review

All 171 hash entries across the four manifests matched their current local files (some files are intentionally referenced by more than one manifest). All five NASA data files are covered by the source manifest. No broken local Markdown links were found.

The independent saved-result audit passed: convergence fits, Gaussian-quadrature reconstruction of pressure integrals, mitigation arithmetic and project inventory. This independently supports the reported headline values without re-running every expensive integration.

The complete advertised command, `python run_all.py --check`, was run using the documented Python 3.11.18, NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.11.2 versions on this Mac. **It returned exit code 1.** Setup passed 14/14, model checks passed 13/13, solver checks passed 13/13, Phase 3 had zero mandatory failures, and Phase 4 passed. Phase 5 stopped with `D01 saved knot array disagrees with its design` at the `np.array_equal` source-knot comparison in `check_optimization.py`.

Further measurement found 50 of 75 designs differed from archived source knots by at most **8.88e-16** in nondimensional coordinates/amplitudes. No design changed feasibility. The largest constraint discrepancy was 6.66e-16 and the largest difference in an initial dimensional metric was 3.98e-13. This is consistent with floating-point portability sensitivity, rather than a material change in the designs; the precise platform/library cause was not isolated.

As a diagnostic only, the exact source-knot comparison was replaced **in memory** with `np.allclose(..., rtol=0, atol=1e-14)`. All remaining Phase 5 checks then passed, including 52/75 feasible designs, 125 stable propagation configurations, saved-waveform metric reconstruction, finalist qualification, and mitigation arithmetic. The repository file was not edited, so the original quick-validation failure remains a real outstanding task. A permanent fix must refresh affected hash manifests and rerun the unmodified pipeline. Detailed logs are saved alongside this review.

A fresh forced rebuild is not part of this review; the roughly 19-minute cold-rebuild result in `docs/PROJECT.md` is a repository claim from the previous run, not a new measurement here.

## Effort estimate

Assuming teammates already understand the material and no new numerical issue emerges, budget roughly **12–20 person-hours** for course alignment, report production, contribution and acknowledgment statements, and final review. This is an estimate of work, not elapsed calendar time. If members still need to make qualifying technical contributions, or the course notes call for substantial derivation changes, the remaining effort is higher. Additional physics, finer front studies and broader optimization are optional extensions for the current scoped project.
