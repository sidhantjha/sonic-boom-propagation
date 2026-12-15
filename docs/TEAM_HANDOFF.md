# Original teammate handoff

This is a historical record of the work assignments. See the [final report](../report/main.pdf) and [current build instructions](../README.md) for the integrated project.

Clone https://github.com/sidhantjha/sonic-boom-propagation.git and work from the repository root. All project-specific background needed for these tasks is now included here; no file on another teammate's laptop is required.

## Read first

- [Repository guardrails](../AGENTS.md)
- [Course assignment PDF](assignment/group-project-2-statement.pdf), with a [searchable text extraction](assignment/group-project-2-statement.txt). The PDF is authoritative if extraction formatting is ambiguous.
- [Repository completion review](REPOSITORY_REVIEW.md). This describes the original `c8b4484` snapshot; a report draft has since been added.
- [Technical reference](PROJECT.md)
- [Results index](../results/README.md)
- [Report draft](../report/main.pdf) and [LaTeX integration file](../report/main.tex)
- [Original validation log](review/validation-review.log) and [tolerance diagnostic](review/optimization-tolerance-diagnostic.log)

The course assignment governs the deliverable. NASA's archived README describes a broader workshop benchmark; its ground-propagation requirements are dataset context, not additional course requirements.

## Shared boundaries

- Agent 1 owns the introduction/model sections and their bibliography. Agent 2 owns the method/verification sections, their bibliography, and the minimal reproducibility fix. The report team owns `report/main.tex`, results, discussion, conclusion, contributions, acknowledgments, and the final compiled PDF.
- Existing `report/main.tex` automatically includes the four new sections when present, replacing its fallback text. Write LaTeX fragments without a document preamble or `\begin{document}`. Use `\section` and `\subsection` as appropriate. Compile from `report/` so relative paths resolve. The report team will refresh the final PDF after merging both workstreams.
- Preserve the independently implemented solver, NASA source bytes, and qualified scientific results. Do not expand the model or invent results, contributions, or evidence of course alignment.
- Use separate branches, such as `agent-1-model` and `agent-2-method`. Avoid editing files owned by the other workstream. Do not commit or push without the teammate's authorization; provide a clear handoff of completed work and checks.
- The report draft's contribution percentages, proposed roles, and AI-use statements require the report team's verification. Their presence does not establish their accuracy. Each member must perform and document a substantive technical contribution.
- Actual AE 370 lecture notes are not included. If your teammate can provide them, use them for course alignment. Otherwise identify that limitation; do not claim the alignment was verified.

## Agent 1 prompt: premise and physical model

Copy this prompt to the first teammate's agent:

```text
Work in a local clone of https://github.com/sidhantjha/sonic-boom-propagation.git.
Read AGENTS.md, docs/TEAM_HANDOFF.md, docs/assignment/group-project-2-statement.pdf
(or its adjacent text extraction), docs/REPOSITORY_REVIEW.md, and docs/PROJECT.md.
Inspect report/main.tex to understand how your sections will be included.

Own and create only:
- report/sections/introduction.tex
- report/sections/model.tex
- report/references-model.bib
- docs/AGENT_1_HANDOFF.md

Produce submission-quality LaTeX covering:
1. Aerospace motivation and the three research questions.
2. Why the engineering question requires numerical solution of an IBVP.
3. NASA LM1021 inputs, provenance, flight conditions, and interpolation.
4. Dimensional acoustic Burgers equation, assumptions, units, and signs.
5. Axial-coordinate, arrival-time, and pressure conversions and their assumptions.
6. Full nondimensionalization, initial/boundary conditions, and parameter ranges.
7. Physical limitations and the distinction between path length and ground range.

Check the derivation against src/model.py, src/waveforms.py, config.py, and
the archived NASA files. Distinguish model assumptions from source facts.
Verify bibliography details and the claims supported by cited references;
use citation keys starting with model-. Do not imply that numerical
verification validates the physical atmosphere or measured ground booms.

Write section fragments, with no preamble or standalone document environment.
The report team owns report/main.tex and the final report PDF. Do not edit
their results, discussion, conclusion, contributions, or acknowledgments.
You may compile in a disposable copy to check integration; do not overwrite
their tracked draft PDF. Ensure there are no unresolved model- citations in
your integrated check.

In docs/AGENT_1_HANDOFF.md, record files produced, checks performed, actual
technical contributions, assumptions reviewed, and remaining uncertainties.
Do not invent contribution percentages or claim access to missing lecture notes.
Do not commit or push without the teammate's authorization.
```

## Agent 2 prompt: method, verification, and reproducibility

Copy this prompt to the second teammate's agent:

```text
Work in a local clone of https://github.com/sidhantjha/sonic-boom-propagation.git.
Read AGENTS.md, docs/TEAM_HANDOFF.md, docs/assignment/group-project-2-statement.pdf
(or its adjacent text extraction), docs/REPOSITORY_REVIEW.md, docs/PROJECT.md,
and both logs under docs/review/. Inspect report/main.tex for integration.

Own and create:
- report/sections/method.tex
- report/sections/verification.tex
- report/references-method.bib
- docs/AGENT_2_HANDOFF.md
You also own the minimal validation-code fix and affected generated artifacts
and manifests needed to restore reproducibility. Avoid unrelated changes.

Review src/solver.py and the checking/study code. Present:
1. Conservative Rusanov flux, centered diffusion, and the semidiscrete operator.
2. Both handwritten SSPRK2 stages and boundary enforcement.
3. Spatial and temporal truncation orders.
4. Combined stability restriction, numerical viscosity, algorithm, and cost.
5. Independent exact-solution and conservation checks.
6. Separate space/time convergence studies, reference sensitivity, grid
   qualification, and boundary independence.

Use AE 370 lecture notes if your teammate supplies them. Otherwise state
that course-framework alignment is still unverified. Use citation keys
starting with method-. Write LaTeX section fragments without a preamble.

Investigate the known portability failure in check_optimization.py:
np.array_equal requires exact equality between regenerated and saved source
knots. On a Mac with Python 3.11.18, NumPy 2.4.6, SciPy 1.17.1, and
Matplotlib 3.11.2, 50/75 designs differed by at most 8.88e-16, without any
feasibility changes. The original pipeline failed on D01. An in-memory
diagnostic using np.allclose(rtol=0, atol=1e-14) for only that comparison
allowed all subsequent optimization checks to pass. No fix was committed.

Reproduce or investigate this behavior on your machine, then implement a
minimal, justified tolerance for that floating-point comparison. Preserve
shape/coverage, ordering, feasibility, provenance, and corruption checks.
Do not relax equality checks indiscriminately or alter scientific values to
force success. Demonstrate that roundoff-sized differences are accepted and
a meaningfully changed source is rejected.

Read the provenance pipeline before editing. Use the supported generation
workflow to refresh any affected artifacts and manifests; do not manually
rewrite hashes to conceal stale results. Run python run_all.py --check with
Python 3.11 and the documented dependencies. Follow AGENTS.md for numerical
changes. A comparison-only validation fix is not a change to the PDE solver.

Report zero mandatory failures separately from the expected unresolved
low-viscosity diagnostic. Bulk metrics are qualified within chosen grid
criteria; shock gradients and front widths remain unresolved. Do not claim
a new full rebuild unless you actually run it.

The report team owns report/main.tex and the final PDF. Do not edit their
results, discussion, conclusion, contributions, or acknowledgments. Compile
in a disposable copy if needed and leave their draft PDF unchanged.

In docs/AGENT_2_HANDOFF.md, record the fix and rationale, environment,
commands and outcomes, numerical/provenance changes, actual technical
contributions, and unresolved items. Do not commit or push without the
teammate's authorization.
```
