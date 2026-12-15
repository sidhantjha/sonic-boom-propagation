# Sonic boom propagation and constrained mitigation of the NASA LM1021 signature

AE 370 Aerospace Numerical Methods · Group Project 2 · Technical reference

## A. Project description

### Executive summary

An independently implemented conservative Burgers solver propagated NASA's LM1021 near-field pressure signatures and evaluated constrained modifications of the original under-track waveform. Exact-solution comparisons and separate refinement studies measured L² orders of 0.9943 for the smooth spatial test, 0.9410 for the traveling-shock spatial test, and 2.0078 for SSPRK2 on a fixed grid. At 5.186 km along the model path, source shaping reduced peak-to-peak pressure from 118.336019 Pa to 111.727706 Pa for D32 and 112.129054 Pa for D21. Both reductions exceed their grid-difference allowances. D32 has the lowest measured objective, while D21 improves all four bulk metrics.

### Motivation and research questions

A supersonic aircraft outruns its small-amplitude acoustic disturbances. Pressure waves accumulate along Mach surfaces, and compressive features can steepen into shocks as the signature propagates. The resulting pressure history depends on the source's distribution of compression and expansion and on atmospheric propagation mechanisms. Low-boom aircraft design seeks to shape that pressure history, which makes the source signature and its evolution useful engineering quantities even in a simplified model. LM1021 supplies a documented low-boom aircraft concept and repeatable off-body CFD inputs. [NASA LM1021 case](https://lbpw.larc.nasa.gov/sbpw2/propagation/lm1021/) · [NASA concept study](https://ntrs.nasa.gov/citations/20130010174)

1. How does a homogeneous nonlinear diffusion model change the positive and negative extremes, pressure range, and squared pressure integral of the LM1021 signatures over a prescribed path?
2. Which constrained source modifications and model parameters most affect those metrics?
3. Are the mitigations larger than the numerical uncertainty measured by refinement?

An arbitrary sampled signature lacks a convenient closed-form solution for the bounded propagation and optimization cases. Nonlinear steepening and diffusive broadening occur together, so the evolution must be integrated and checked for spatial and propagation-step error. The engineering objectives are reproducible propagation, verification against independent analytical solutions, numerical qualification of the bulk metrics, and a controlled comparison of shaped sources. The experiment uses a planar homogeneous medium, constant effective viscosity, a prescribed path, and idealized source modifications.

## B. NASA inputs and reference conditions

The NASA archive contains a near-field CFD cylinder cut, with no experimental ground-level waveforms. The five files were retrieved on 2026-12-08. Original byte counts and SHA-256 hashes are in [the source manifest](../data/sources.json) and [data provenance](../data/README.md). The case page and archived README supply the workshop conditions. The direct file URLs below are the recorded NASA paths. The archive provides offline reproducibility even if NASA download availability changes.

| File | Role |
| --- | --- |
| [Workshop README](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/README) | Flight conditions, workshop conventions, and references |
| [lm1021_dpp.plt](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/near-field/lm1021_dpp.plt) | Nonuniform Tecplot pressure cuts |
| [Realistic profile 1](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/atmospheric_profile_1.txt) | Archived workshop alternative, including wind and humidity |
| [Realistic profile 2](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/atmospheric_profile_2.txt) | Archived workshop alternative, including wind and humidity |
| [Standard atmosphere](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/standard_atmo.txt) | Dry homogeneous reference interpolated at cruise altitude |

NASA lists the pressure and atmosphere files in two browsable directories and states that the hosted files are in the public domain. [Near-field downloads](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/near-field/) · [Atmosphere downloads](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/)

NASA supplied Mach 1.6, cruise altitude 16,764 m, extraction radius 222.59 m, $R/L=3.1299$, and the workshop ground reflection factor 1.9. This homogeneous case omits reflection. The Tecplot columns are $X$ in metres and dimensionless $dp/p$. There are 3,725 samples across 19 roll zones from −90° to +90° at 10° spacing. All zones have finite, strictly increasing $X$ and nonuniform spacing. The archive spans $X=273.0424161$ to 508.2333274 m and $dp/p=-0.013517$ to $+0.014001$ across the full cylinder. The chosen 0° cut is under-track. The ±30° cuts are off-track and identical in this archive, with 198 samples per cut versus 199 for 0°. Roll describes the source extraction around the cylinder.

The two realistic profiles each contain 16 levels, from 214 m to 30,680 m and 30,740 m, respectively. The standard reference supplies eight temperature/pressure entries over 0–84,852 m and 69 relative-humidity entries over 0–47,000 m. Wind components in the realistic files point toward east and north. The loaders preserve the independent altitude tables and original pressure sample ordering. The project checks finite values, increasing altitude, positive temperatures and pressures, decreasing pressure with altitude, and humidity from 0% through 100%.

### Source coordinates, pressures and scales

The workshop defines $M=1.6$, $h=16{,}764$ m, $R=222.59$ m and $R/L=3.1299$. Use the workshop standard atmosphere as the homogeneous source reference. Its rows at 11,000 and 20,000 m both give 216.6502 K and pressures 22,679.54 and 5,497.27 Pa. Treat altitude on the table's own scale. In the isothermal hydrostatic ideal-gas model, $d\ln p_0/dh=-g/(R_{\rm air}T)$ is constant. Log-linear interpolation between both supplied pressures implements this shape with a layer-averaged slope and honors both tabulated endpoints:

$$
w=\frac{16764-11000}{20000-11000},\qquad p_0=22679.54\left(\frac{5497.27}{22679.54}\right)^w .
$$

Temperature is linearly interpolated and constant across this bracket. With $R_{\rm air}=287.05287\ {\rm J/(kg\,K)}$ and $\gamma=1.4$, use $\rho_0=p_0/(R_{\rm air}T_0)$, $c_0=\sqrt{\gamma R_{\rm air}T_0}$. This defines the baseline reference without requiring a geometric-to-geopotential altitude conversion or applying a second pressure adjustment. The standard-profile RH table is archived and unused in the dry-air calculation. [LM1021 case and conditions](https://lbpw.larc.nasa.gov/sbpw2/propagation/lm1021/) · [NASA README](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/README) · [Archived standard atmosphere](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/atmospheric_profiles/standard_atmo.txt) · [NASA hydrostatic-interpolation guidance](https://lbpw.larc.nasa.gov/sbpw2/propagation/) · [U.S. Standard Atmosphere 1976, Part 1](https://ntrs.nasa.gov/citations/19770009539)

### Axial coordinate and sign

The workshop README identifies the file as a CFD cylinder cut. Anderson et al. define the streamwise axis as positive aft in the workshop's cylindrical convention and use $(X-R\sqrt{M^2-1})/L$ for the nose-Mach-cone-aligned coordinate. Their §IV.B gives the same LM1021 radius and flight conditions. At fixed $R$, the Mach-cone alignment only shifts the axial origin. The comparison paper also starts from an axial cylinder cut and uses a Mach-cone-based spatial shift in Eq. (1) for its own aircraft. Equation (1) there is a spatial normalization. [Anderson et al., §II, Eq. (1), Fig. 3, and §IV.B](https://ntrs.nasa.gov/citations/20170011145) · [Comparison paper, §2.1.2, Eq. (1)](https://www.mdpi.com/2226-4310/11/12/962)

To obtain time in the homogeneous baseline, freeze the steady pattern in the frame translating with the aircraft at $U=M c_0$. Take a stationary probe on a rail parallel to the flight path at the chosen radial offset. If $z$ denotes forward position in the atmosphere frame, the probe's aft-positive coordinate relative to the aircraft is $z_{\rm aircraft}(t)-z_{\rm probe}$ plus a constant origin offset, so it increases at $U$. The probe moves through the pattern from smaller to larger $X$. At the initialization station subtracting a constant time origin gives

$$
X_0=273.0424161\ {\rm m},\qquad
\tau=\frac{X-X_0}{U},\qquad X=X_0+U\tau.
$$

This also follows from a local Mach-plane projection. For Mach angle $\mu$, the magnitude of the axial projection on the wave normal is $\sin\mu=1/M$. An axial separation $\Delta X$ therefore represents normal spacing $\Delta X/M$, which takes $\Delta X/(M c_0)$ to cross a fixed probe. Dividing the raw axial length directly by $c_0$ would correspond to treating it as a wave-normal length. Neither argument requires knowing the absolute CFD axial datum. The resulting intervals are arrival-time offsets of the frozen near-field pattern under the stated assumptions, with no wind or arbitrary ray Doppler correction.

### Pressure and common scales

Interpret NASA's $dp/p$ as $\Delta p/p_\infty$, the normalized CFD perturbation relative to freestream pressure. The homogeneous model identifies its source $p_\infty$ with the computed standard-air $p_0$ at cruise, so $p=p_0(dp/p)$ and $dp/p=p/p_0$. The original CFD run's exact freestream pressure is unspecified in the archived README. The Pascal values are pressure perturbations for this explicitly chosen reference, so the source ratio remains the direct reproducible quantity. PCBoom §3.3.1 defines the overpressure-to-ambient ratio used for weakly nonlinear aging. [NASA source README](https://lbpw-ftp.larc.nasa.gov/sbpw2/propagation/lm1021/README) · [PCBoom v7, §3.3.1, Eq. (16)](https://ntrs.nasa.gov/api/citations/20220007177/downloads/PCBOOMTechRefFinal20221230Corrected.pdf#page=40)

| Quantity | Definition | Value |
| --- | --- | ---: |
| $T_0$ | Reference air temperature | 216.6502 K |
| $p_0$ | Reference ambient pressure | 9,150.585866 Pa |
| $\rho_0$ | Reference density | 0.147139038 kg/m³ |
| $c_0$ | Reference sound speed | 295.069630 m/s |
| $U$ | $M c_0$ | 472.111408 m/s |
| $L$ | $R/(R/L)$ | 71.117288 m |
| $T_*$ | $L/U$ | 0.150636665 s |
| $P_*$ | $0.01p_0$, common pressure scale | 91.505859 Pa |
| $S_*$ | $T_* /(A P_*)$ | 5,185.635590 m |
| $\beta,\ A$ | Ideal-gas nonlinearity and dimensional coefficient | 1.2, $3.1745326\times10^{-7}$ s/(Pa·m) |
| $D_{\rm eff}$ | $\nu T_*^2/S_*$ at baseline $\nu=10^{-3}$ | $4.3758194\times10^{-9}$ s²/m |

## C. Governing equation and initial-boundary value problem

### Dimensional model

Let $p=p_{\mathrm{total}}-p_0$ be acoustic pressure perturbation in Pa. The reference ambient pressure $p_0$ (Pa), density $\rho_0$ (kg/m³), and small-signal sound speed $c_0$ (m/s) are constant. Let $s$ (m) measure acoustic path length from the near-field initialization station in the direction of propagation. It starts at zero even though the CFD extraction radius $R$ is 222.59 m. The aircraft altitude, cylinder radius, and source waveform coordinate $X$ are separate quantities. In a quiescent reference medium define retarded time $\tau=t-t_{\rm ref}-s/c_0$ (s). At a fixed station, increasing $\tau$ means later arrival.

The planar, constant-coefficient reduction of the dimensional augmented Burgers equation is

$$
\boxed{p_s+\partial_\tau\left(-\frac{A}{2}p^2\right)=D_{\rm eff}\,p_{\tau\tau}},
\qquad A=\frac{\beta}{\rho_0c_0^3},\qquad \beta=\frac{\gamma+1}{2}.
$$

Here $\beta$ is the dimensionless ideal-gas nonlinearity coefficient. PCBoom Eq. (16) gives the weakly nonlinear phase speed $c(p)=c_0[1+\beta p/(\gamma p_0)]$. With $\rho_0c_0^2=\gamma p_0$, the reciprocal speed to first order gives $d\tau/ds=1/c(p)-1/c_0\approx-Ap$. Thus compressions ($p>0$) arrive earlier and advect toward smaller $\tau$. The inviscid transport equation along these characteristics is $p_s-Ap\,p_\tau=0$. The sign agrees with the nonlinear term on the right of Eq. (3) in the model comparison paper. [PCBoom v7, §3.3.1, Eq. (16), p. 27](https://ntrs.nasa.gov/api/citations/20220007177/downloads/PCBOOMTechRefFinal20221230Corrected.pdf#page=40) · [Comparison paper, §2.1.2, Eq. (3)](https://www.mdpi.com/2226-4310/11/12/962)

To obtain the retarded-time equation from the forward transport relation, start from $p_s|_t+c(p)^{-1}p_t=0$. Since $\tau_s|_t=-1/c_0$ and $\tau_t=1$, $p_s|_t=p_s|_\tau-c_0^{-1}p_\tau$ and $p_t=p_\tau$. The first-order expression for reciprocal propagation speed then gives $p_s|_\tau-Ap\,p_\tau=0$. With constant $A$, $-Ap\,p_\tau=\partial_\tau(-Ap^2/2)$. Add the effective curvature term at fixed $s$ to retain conservative convection and linear smoothing.

$D_{\rm eff}>0$ (s²/m) is a constant effective coefficient on retarded-time curvature. Its form follows the classical term $\delta/(2c_0^3)$ with sound diffusivity $\delta$ in m²/s. The numerical value used here comes from a selected dimensionless viscosity, with no calibration to atmospheric absorption, observed rise time, or loudness. For a Fourier mode $e^{i\omega\tau}$ the diffusion term multiplies its amplitude by $e^{-D_{\rm eff}\omega^2s}$ in the linear diffusion limit. The left-hand terms and diffusion each have units Pa/m, since $A$ has units s/(Pa·m), $p_\tau$ has Pa/s, and $p_{\tau\tau}$ has Pa/s². [Comparison paper, Eq. (3)](https://www.mdpi.com/2226-4310/11/12/962) · [PCBoom v7, §3.3.3, Eqs. (27)–(28), printed p. 32](https://ntrs.nasa.gov/api/citations/20220007177/downloads/PCBOOMTechRefFinal20221230Corrected.pdf#page=45)

The baseline uses plane progressive waves, weak nonlinearity, zero mean wind, and a dry calorically perfect gas. The constant medium removes impedance variation, refraction and weather effects. The plane-wave assumption removes geometric amplitude spreading. Effective diffusion allows a controlled exploration of shock thickening while molecular relaxation, turbulence, ray tracing, and ground reflection are outside the baseline. Accordingly the model can study waveform evolution over prescribed $s$, with no prediction of ground arrival, footprint, loudness, or measured pressure. The weak-disturbance ratio is small initially ($\max|p|/p_0=0.014001$ for the selected rolls). [Rallabhandi, Nemec and Aftosmis, §II, Eq. (1) and §II.B](https://ntrs.nasa.gov/citations/20230005332) · [Lonzaga, slides 3–5 and 7–10](https://ntrs.nasa.gov/citations/20220009972)

### Nondimensionalization and computational domain



Set $\xi=\tau/T_*$, $\sigma=s/S_*$, $u=p/P_*$. The inverse multiplies by the three respective scales. Substituting $p_s=(P_*/S_*)u_\sigma$, $\partial_\tau p^2=(P_*^2/T_*)\partial_\xi u^2$, and $p_{\tau\tau}=(P_*/T_*^2)u_{\xi\xi}$ and dividing by $P_*/S_*$ gives

$$
u_\sigma+\frac{A P_* S_*}{T_*}\partial_\xi(-u^2/2)
      =\frac{D_{\rm eff}S_*}{T_*^2}u_{\xi\xi}.
$$

The nonlinear coefficient is one by the choice of $S_*$. The computational equation is

$$
\boxed{u_\sigma+\partial_\xi f(u)=\nu u_{\xi\xi},\qquad
f(u)=-u^2/2,\qquad \nu=\frac{D_{\rm eff}S_*}{T_*^2}.}
$$

All three independent scales have units of their dimensional variable. The data reduce algebraically to $\xi=(X-X_0)/L$ and $u=(dp/p)/0.01$. This keeps the normalized problem reproducible directly from the archive, with each roll sharing the same scales and no amplitude sign reversal or mean removal.

The scales can also be derived directly by requiring $A P_* S_*/T_*=1$ with $P_*=0.01p_0$ and the source duration scale $T_*=L/U$. Thus $S_*=T_* /(A P_*)$. The nonlinear flux moves positive and negative values in opposite directions since $f'(u)=-u$. Diffusion reduces curvature and balances steepening. Writing the dimensional flux as $-Ap^2/2-D_{\rm eff}p_\tau$ gives one total conservative flux. The double derivative is the linear effective-loss term first derived above.

Use the waveform domain $-3\le\xi\le7$ and propagation interval $0\le\sigma\le1$. Set $u(\xi,0)=I_{\rm roll}(\xi)$ for roll $-30^\circ,0^\circ,+30^\circ$, where $I_{\rm roll}$ is linear between the original sample knots. Append zero anchors $0.01$ dimensionless units outside each outer knot and set the exterior to zero. This preserves the knots, including the $\pm30^\circ$ first value $dp/p=-2\times10^{-6}$, while avoiding a jump into the artificial zero exterior. The width is about 0.71 m axially, comparable to the roughly 0.45 m dense source spacing. The existing sparse tail segments remain straight between the distant original samples. They contribute to the squared integral but do not resolve physical tail shape. Phase 1 figures plot the initial data.

Set $u(-3,\sigma)=u(7,\sigma)=0$ for a homogeneous far-field perturbation. This holds at the initial corners. Use 8,192 uniform intervals by default and inspect 1,024–16,384 intervals for sampling sensitivity. The input screening envelope was $\nu\in[10^{-4},5\times10^{-3}]$. The aircraft runs reported here used $10^{-4}$, $0.001$, $0.0015$, and $0.002$ as specified in the resolution and sensitivity studies. Output planes are $\sigma=0,0.25,0.5,1$. These are modeling controls, not ground distances or calibrated absorption values. The reference nonlinear-to-diffusive ratio is $1/\nu$, or 1,000 at baseline.

At $\sigma=1$, $a=\max|u_0|=1.4001$ bounds inviscid drift by 1.4001. The heat-kernel standard deviation at the largest proposed viscosity is $\sqrt{2\nu\sigma}=0.1$. The initial minimum zero padding is 2.99, exceeding the heuristic drift-plus-six-standard-deviation margin of 2.0001. Diffusion has infinite support and discrete numerical diffusion adds spreading. Before aircraft studies compare against a domain extended by at least one unit on both sides, with the same spacing and aligned interior coordinates. Compare the common interior in relative maximum norm and compare peak magnitudes and squared integrals, targeting discrepancies below $10^{-3}$. Also monitor the outer padding during propagation and the end-face flux estimate at saved planes. Boundary-pinned values themselves cannot diagnose contamination.

For sampling metrics use the extrema and exact segment integral of the squared piecewise-linear function. Over a segment of width $h$ joining $u_a$ and $u_b$, integrating its linear polynomial squared gives $h(u_a^2+u_au_b+u_b^2)/3$. Multiply $\int u^2d\xi$ by $P_*^2 T_*$ for Pa²·s. Comparing original knots to uniform-grid knots measures initial representation error only. A finer grid adds no CFD information. Validation uses relative and absolute $10^{-12}$ for identities and round trips in double precision, allowing multiple arithmetic operations and log interpolation. The separate engineering acceptance budgets of 5% per peak magnitude and 1% for the squared integral are screening limits for initial grid selection. They are neither estimates of CFD error nor convergence criteria for propagation.

## D. Numerical method and stability

Use first-order global Rusanov (global Lax–Friedrichs) convective flux, second-order centered diffusion, and explicit two-stage SSPRK2 in propagation distance. The one global coefficient simplifies the scalar monotonicity proof and avoids a per-interface nonlinear solve. This derivation uses standard Taylor expansion and stability arguments and is provisional pending comparison with AE 370 lecture notes, which were unavailable in the workspace.

Place nodes $\xi_j=-3+jh$ for $j=0,\dots,N$ with $h=10/N$. Hold the two endpoint states at their Dirichlet values at every stage and update the interior nodes by flux differences. Integrating the conservation law over a width $h$ centered on node $j$ yields the difference of face fluxes divided by $h$. Approximate interior states by nodal values, with piecewise constant reconstruction for convection and a secant for the face diffusion gradient:

$$
F_{j+1/2}=\tfrac12[f(u_j)+f(u_{j+1})]-\tfrac a2(u_{j+1}-u_j),
\quad
G_{j+1/2}=F_{j+1/2}-\nu\frac{u_{j+1}-u_j}{h},\quad
L_j(u)=-\frac{G_{j+1/2}-G_{j-1/2}}{h}.
$$

Use $a\ge\max|f'(u)|=\max|u|$, evaluated as the stage maximum by default. The initial amplitude is an upper bound for the homogeneous zero-boundary problem. The temporal convergence test holds the admissible speed fixed to isolate integration order. The common face flux cancels in a sum over interior nodes, leaving the two end-face fluxes. Expanding the residual gives a centered first derivative of $f$ and the three-point centered Laplacian:
$$
L_j=-\frac{f(u_{j+1})-f(u_{j-1})}{2h}
+\left(\nu+\frac{ah}{2}\right)
 \frac{u_{j+1}-2u_j+u_{j-1}}{h^2}.
$$

For a smooth solution the centered derivative has leading error $h^2(f(u))_{\xi\xi\xi}/6$ and centered diffusion has leading error $\nu h^2 u_{\xi\xi\xi\xi}/12$. The Rusanov term adds $ah\,u_{\xi\xi}/2+O(h^3)$ to the residual. Expect first-order spatial convergence overall for smooth solutions with compatible boundary treatment. Near under-resolved steep fronts the numerical viscosity broadens gradients and peak and rise-time errors need separate inspection. For example, the default grid's $ah/2\approx8.55\times10^{-4}$ is comparable to the baseline $\nu$ and exceeds the low end of the proposed sweep. Interpret low-viscosity runs only after grid refinement tests.

For $k=\Delta\sigma$, implement
$$
u^{(1)}=u^n+kL(u^n),\qquad
u^{n+1}=\tfrac12 u^n+\tfrac12[u^{(1)}+kL(u^{(1)})].
$$
Taylor expansion gives $u^{n+1}=u^n+kL(u^n)+k^2L'(u^n)L(u^n)/2+O(k^3)$. The method has second-order global propagation-step accuracy for the smooth semidiscrete system. Use one coupled residual at both stages. Rallabhandi et al. use conservative flux differences and second-order Runge–Kutta for their nonlinear subproblem, with different reconstruction and operator splitting choices. [Rallabhandi et al., §II.A, Eqs. (2)–(4), pp. 3–4](https://ntrs.nasa.gov/citations/20230005332)

### Stability restriction

For forward Euler, differentiate the update at node $j$ with respect to its three input states, keeping $a$ fixed. The center derivative is $1-C-2r$, and the left and right derivatives are $r+k(a+f'(u_{j-1}))/(2h)$ and $r+k(a-f'(u_{j+1}))/(2h)$, where $C=ak/h$ and $r=\nu k/h^2$. Both neighbor derivatives are nonnegative since $|f'|\le a$. If $C+2r\le1$, the update is monotone. Constant states are preserved by the interior stencil, so comparison with constant upper and lower bounds yields a maximum principle with admissible boundary states. SSPRK2 combines two such forward-Euler maps with the previous solution and inherits the same sufficient restriction. This also justifies reusing the initial amplitude bound for the LM1021 case.

$$
k\le \frac{1}{a/h+2\nu/h^2}.
$$

The pure limits are $h/a$ and $h^2/(2\nu)$. Apply safety factor 0.8 to the combined reciprocal sum and shorten the final step to hit a requested plane. Dimensional propagation steps are $\Delta s=S_*k$. For time-dependent verification boundaries bound all stage boundary values as well. In the diffusion-limited regime halving $h$ quarters the step and roughly octuples the cost at fixed propagation distance.

### Implementation and cost

The method of lines applies the conservative nodal face-difference formula to produce an ODE system $du_j/d\sigma=L_j$. The spatial operator is also expressible as centered finite differences plus the leading Rusanov diffusion. Centered convection alone lacks the monotone forward Euler bound near steep fronts. The Rusanov term enforces the bound while retaining conservative face cancellation. SSPRK2 improves propagation-step accuracy over forward Euler and retains a convex combination of stable Euler stages. Implicit diffusion could reduce the diffusion-step restriction at the cost of a linear solve and a different integration analysis. The verified explicit scheme sufficed for these bulk metrics.

Each stage uses $O(N)$ vector operations and working memory. Saving $m$ planes costs $O(mN)$ memory and $K$ accepted steps cost $O(KN)$ time. In the diffusion-limited regime $K=O(h^{-2})$ at fixed propagation distance, giving $O(N^3)$ work.

```text
initialize the sampled waveform and enforce its initial boundary values
for each requested propagation plane in order:
    while the current coordinate is below that plane:
        bound the stage speed and compute 0.8 / (a/h + 2 nu/h²)
        cap the step at the plane and any verification-only step cap
        tighten the step if the next prescribed endpoint trace raises the bound
        Euler stage = state + k times conservative residual
        set stage endpoints at the new coordinate or use periodic wrap
        test the second-stage bound and evaluate its conservative residual
        average the old state with the second Euler update
        enforce accepted endpoints, check finiteness, and advance
    save the requested state
```

The solver also supports periodic wrap on distinct grid points and exact time-dependent Dirichlet traces. At a stage with a fixed admissible speed the linearized stencil coefficients in the stability derivation are nonnegative under the joint bound. Using each stage's maximum keeps the actual update within that bound. In the smooth fixed-operator temporal test the one-step defect is $O(k^3)$ and the accumulated error is $O(k^2)$. The spatial error is $O(h)$ overall because of convection. The exact AE 370 lecture material was unavailable, so the final report team should compare terminology, derivations and expectations with the course materials.

## E. Independent verification, convergence and grid qualification

### Exact-solution derivations

For a traveling profile $U(z)$ with $z=\xi-v\sigma$, substitute $u_\sigma=-vU'$ and $u_{\xi\xi}=U''$. After integration and matching the left state,
$$
\nu U'=f(U)-f(u_L)-v(U-u_L).
$$
The right constant state gives $v=[f(u_R)-f(u_L)]/(u_R-u_L)=-(u_L+u_R)/2$. For $f=-u^2/2$ this simplifies to $\nu U'=(U-u_L)(u_R-U)/2$. With $\Delta=u_R-u_L>0$, separation gives $\ln[(U-u_L)/(u_R-U)]=\Delta z/(2\nu)$ for a centered shock. Solving for $U$ yields the increasing hyperbolic tangent below. The numerical test prescribes the exact initial waveform and the exact moving endpoint values.

For the periodic solution let $w=\log\phi$ with $\phi>0$ and $\phi_\sigma=\nu\phi_{\xi\xi}$. The chain rule gives $w_\sigma=\nu(w_{\xi\xi}+w_\xi^2)$. Differentiate in $\xi$ and set $u=2\nu w_\xi$ to obtain $u_\sigma=\nu u_{\xi\xi}+uu_\xi$, the required negative-flux equation. The periodic cosine heat mode below gives a positive $\phi$, a smooth exact initial waveform and matching periodic traces.

The independent solutions confirm first-order spatial convergence for the Rusanov discretization and second-order propagation-step convergence for SSPRK2 on a fixed spatial operator. The LM1021 under-track runs qualify the baseline bulk metrics on the finest practical grid. The front metrics and the low-viscosity configuration remained unresolved at the tested resolutions.

### Independent analytical verification

The equation is $u_\sigma+(-u^2/2)_\xi=\nu u_{\xi\xi}$. Each run uses the corresponding exact solution at $\sigma=0$ and an independently evaluated exact solution at the comparison plane.

- **Periodic Cole–Hopf.** On $[0,2\pi)$, let $b=0.55e^{-\nu\sigma}$ and $\phi=1+b\cos\xi$. Then $\phi_\sigma=\nu\phi_{\xi\xi}$, and $u=2\nu\,\partial_\xi\log\phi=-2\nu b\sin\xi/(1+b\cos\xi)$. The plus sign in the logarithmic derivative is required by the negative Burgers flux. Use periodic boundary conditions, $\nu=0.08$, and $\sigma=1$.
- **Traveling shock.** Let $u_L=-0.2$, $u_R=0.8$, $v=-(u_L+u_R)/2=-0.3$, and $\Delta=u_R-u_L=1$. Then $u=(u_L+u_R)/2+(\Delta/2)\tanh[\Delta(\xi-v\sigma)/(4\nu)]$. Integrating the traveling-wave equation gives $\nu U'=(U-u_L)(u_R-U)/2$, so the profile increases in $\xi$ and moves left. Use exact time-dependent endpoint traces on $[-3,3]$, $\nu=0.05$, and $\sigma=0.6$. See the [full sign derivation](#exact-solution-derivations).

For $e=u_{\rm num}-u_{\rm exact}$, evaluate $L^1=\sum_j w_j|e_j|$, $L^2=(\sum_j w_j e_j^2)^{1/2}$, and $L^\infty=\max_j|e_j|$. Use periodic rectangle weights or trapezoidal endpoint weights for a closed domain. Relative $L^2$ divides by the reference norm with the same weights.

| Case | Nodes | Absolute L¹ | Absolute L² | Relative L² | L∞ | Steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cole–Hopf | 640 | 2.02799e−4 | 1.17673e−4 | 7.31839e−4 | 9.59495e−5 | 2,088 |
| Traveling shock | 1,201 | 3.42963e−3 | 3.72591e−3 | 2.60356e−3 | 5.80455e−3 | 3,121 |

The fine comparisons require both relative L² and L∞ divided by the exact waveform range below 0.5% (periodic) or 1% (shock), as in Phase 2. The inexpensive regression uses 160 and 401 nodes and a 2.5% screening threshold for their larger first-order spatial errors. [Solutions and pointwise errors](../results/figures/phase3_analytical_verification.pdf) · [Error CSV](../results/tables/phase3_analytical_errors.csv) · [Profile CSV](../results/tables/phase3_analytical_profiles.csv)

### Spatial convergence

Refine from 48 to 768 intervals by doubling. The periodic grid excludes the duplicate endpoint, and the shock grid includes both endpoints. Start from half the initial safe step and halve that cap again for the reported run. The largest change from this last time refinement, normalized by the exact PDE error in the corresponding norm, is 0.0215% for Cole–Hopf and 0.0529% for the shock. Both are below the 1% contamination budget.

| Intervals | Periodic L² | Pairwise order | Shock L² | Pairwise order |
| ---: | ---: | ---: | ---: | ---: |
| 48 | 1.52581e−3 | — | 7.26350e−2 | — |
| 96 | 7.75246e−4 | 0.977 | 4.08492e−2 | 0.830 |
| 192 | 3.90425e−4 | 0.990 | 2.18593e−2 | 0.902 |
| 384 | 1.95868e−4 | 0.995 | 1.13403e−2 | 0.947 |
| 768 | 9.80920e−5 | 0.998 | 5.78058e−3 | 0.972 |

Log–log regression over the four finest levels gives L¹, L², and L∞ slopes of **0.9939, 0.9943, 0.9943** (periodic) and **0.9628, 0.9410, 0.9159** (shock). The acceptance band is 0.85–1.15 for each norm. It allows the finite-resolution shock to approach order one from below while distinguishing it from zero-order or second-order behavior. [Spatial convergence figure](../results/figures/phase3_spatial_convergence.pdf) · [Spatial CSV with steps, errors and orders](../results/tables/phase3_spatial_convergence.csv)

### Propagation-step convergence

Use the same 48-node periodic spatial operator for all runs, with one fixed admissible Rusanov speed equal to the maximum initial amplitude. Each tested step divides $\sigma_f=1$ exactly. The independent variable is $k$, and the comparison is against the same-grid SSPRK2 run at $k=1/8192$. Comparing the two fine references ($1/4096$ and $1/8192$) changes the error by at most 0.293% of the finest production-step error across the three norms, below the 1% reference-sensitivity budget. The finest relative L² error is $2.11\times10^{-8}$, above the $10^{-11}$ roundoff screen. The reference itself differs from the exact PDE solution by $1.62\times10^{-3}$ in absolute L², which illustrates why comparison to the PDE solution would hide the temporal rate on this fixed grid.

| Step k | Steps | Absolute L² vs same-grid reference | Pairwise order |
| ---: | ---: | ---: | ---: |
| 1/16 | 16 | 8.90611e−7 | — |
| 1/32 | 32 | 2.18631e−7 | 2.026 |
| 1/64 | 64 | 5.41692e−8 | 2.013 |
| 1/128 | 128 | 1.34800e−8 | 2.007 |
| 1/256 | 256 | 3.36014e−9 | 2.004 |

The four-finest-level slopes are **2.0065, 2.0078, 2.0092** in L¹, L², and L∞. All fall within the 1.85–2.15 band. Maximum $C+2r$ was 0.634 for this temporal study and 0.8 across all Phase 3 integrations. [Temporal convergence figure](../results/figures/phase3_temporal_convergence.pdf) · [Temporal CSV](../results/tables/phase3_temporal_convergence.csv) · [Reference CSV](../results/tables/phase3_temporal_references.csv)

### LM1021 grid and front resolution

Use the original NASA under-track knots with the Phase 1 pressure and coordinate scales. Evaluate the same padded piecewise-linear initial waveform on each grid. Compare at $\sigma=0.25,0.5,1$ using the fine nodes and linear interpolation of the preceding grid. The propagation comparison includes the remaining differences in sampled initial data as well as the marching error. The initial bulk error at 32,769 nodes is 0.251% against the original knot interpolant, and the largest initial bulk difference between the finest pair is 0.0924%. The original tail sampling remains a source of uncertainty.

The bulk change is the maximum relative change in positive peak, negative peak magnitude, peak-to-peak pressure and squared integral, normalized by each corresponding fine-grid metric. Maximum absolute gradient uses the slopes of the piecewise-linear numerical waveform. The equivalent front width is peak-to-peak pressure divided by the steepest positive $dp/d\tau$. The negative flux makes rising pressure a compressive front. This width is a reproducible slope proxy using the full waveform pressure range. It does not represent a measured shock thickness. Each acceptance check uses the largest change across **all three** propagated planes.

| Viscosity | Finest bulk change | Finest gradient/width change | Relative L² gap at σ=1 | Disposition |
| ---: | ---: | ---: | ---: | --- |
| 0.001 | 0.992% | 12.775% | 0.610% | Bulk passes 1%, fronts miss 5% |
| 0.0001 | 1.403% | 65.303% | 1.380% | Bulk and fronts remain unresolved |

| Viscosity | Positive peak (Pa) | Negative magnitude (Pa) | Peak-to-peak (Pa) | Squared integral (Pa²·s) | Max gradient (kPa/s) | Equivalent width (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.001 | 71.029 | 47.037 | 118.066 | 414.809 | 42.061 | 2.807 |
| 0.0001 | 72.705 | 49.705 | 122.410 | 422.642 | 210.502 | 0.582 |

The second table is for 32,769 nodes at $\sigma=1$. The low-viscosity bulk gap at that single plane is 0.818%, which would hide the failure at $\sigma=0.25$ if used alone. The pilot used 1,025–8,193 nodes, then added 16,385 and 32,769 only when the previous pair missed one or both targets. Both viscosities exhausted the candidate list. Cost estimates used the raw amplitude bound and combined step restriction before each integration. The finest baseline and low-viscosity runs took 30,355 and 6,355 steps, respectively. The 32,769-node baseline run was estimated at up to 1.07 billion node-steps. [Bulk convergence figure](../results/figures/phase3_grid_independence.pdf) · [Front resolution figure](../results/figures/phase3_shock_resolution.pdf) · [Grid metrics, runtime and step CSV](../results/tables/phase3_grid_resolution.csv)

#### Numerical viscosity

A smooth-region expansion of the Rusanov flux contributes $(ah/2)u_{\xi\xi}$. Because the implementation uses a global maximum speed at each stage, the resulting coefficient is spatially uniform within that stage but changes with the evolving waveform. The modified-equation estimate explains the local smoothing of gradients in smooth regions. It is an indicator of dissipation, rather than an exact equivalent viscosity for the full front or integration history.

| Nodes | Baseline initial $ah/(2\nu)$ | Low-viscosity initial $ah/(2\nu)$ |
| ---: | ---: | ---: |
| 1,025 | 6.836 | 68.364 |
| 2,049 | 3.418 | 34.182 |
| 4,097 | 1.709 | 17.091 |
| 8,193 | 0.855 | 8.546 |
| 16,385 | 0.427 | 4.273 |
| 32,769 | 0.214 | 2.136 |

At $\sigma=1$ on the finest grids the ratios fall to 0.118 and 1.212. Low-viscosity dissipation remains dominated by the numerical contribution even there. [Dissipation figure](../results/figures/phase3_numerical_dissipation.pdf)

#### Boundary independence

Compare $[-3,7]$ against $[-4.25,8.25]$ using 32,769 and 40,961 nodes. The shared coordinates, spacing, viscosities, output planes and initial waveform representation match. The computed differences in waveform and metrics were exactly zero in double precision at every saved plane for both viscosities. Amplitudes in the outer 0.5 units on either side, including the corresponding points on the enlarged domain, were also zero. The end-face flux magnitude bound at those planes was zero. The validation limit on normalized waveform and metric differences and relative edge amplitude is $10^{-3}$. This validates the boundaries for the tested distances and initial waveform. [Domain comparison figure](../results/figures/phase3_boundary_independence.pdf) · [Boundary metrics CSV](../results/tables/phase3_boundary_independence.csv) · [Boundary profile CSV](../results/tables/phase3_boundary_profiles.csv)

### Recommended configurations

| Purpose | Configuration and scope |
| --- | --- |
| Baseline propagation | 32,769 nodes at $\nu=10^{-3}$ with the adaptive 0.8 controller for bulk metrics through $\sigma=1$. The largest accepted step in the tested run was $3.33\times10^{-5}$. Front metrics are unresolved. |
| Low-viscosity propagation | No tested grid qualifies across the output planes. Use 32,769 only as an exploratory upper-resolution result. The largest accepted step there was $1.68\times10^{-4}$. |
| Parameter sweeps | Screen baseline-like bulk trends at 16,385 nodes, then confirm selected cases at 32,769 or finer. The measured preceding-pair bulk gap at 16,385 reached 1.86%, so this is a screening grid. Changes in viscosity or waveform require reassessing their own grid error. |
| Final optimization verification | Start at 32,769 for baseline bulk objectives, then use a finer comparison for each candidate waveform. Require front qualification before using gradient or width objectives. Review a conservative limited reconstruction, such as MUSCL with SSPRK2, if first-order refinement is too expensive. |

The formal mathematical verification requirements pass. The low-viscosity failure and unresolved front accuracy limit subsequent engineering uses of the first-order method. No viscosity was adjusted to improve grid agreement. The [manifest](../results/tables/phase3_manifest.json) records total study time, software versions, and input and artifact hashes. Per-run wall times in the CSVs exclude plotting and environment startup.

### Initial representation, mass and solver regressions

The setup check passed 14/14 and the model check passed 13/13. All five archive SHA-256 hashes matched. The three Phase 1 PNGs were regenerated and visually inspected.

The homogeneous standard-air reference at 16,764 m gives 216.6502 K, 9,150.585866 Pa, 0.147139038 kg/m³ and 295.069630 m/s. The frozen axial-cut map uses the Mach 1.6 aircraft speed of 472.111408 m/s. Source duration is 0.494125 s for 0° and 0.492778 s for ±30°. Reference-scaled source extrema are −79.912066 to +128.117353 Pa for 0° and −121.181209 to +90.590800 Pa for ±30°.

| Roll | Positive peak change | Negative peak magnitude change | Original squared integral in normalized variables | Squared integral change |
| --- | ---: | ---: | ---: | ---: |
| −30° and +30° | −0.0324% | −0.4489% | 0.35940594 | −0.0156% |
| 0° | −1.2318% | −0.2720% | 0.38680310 | −0.0140% |

The default 8,193 nodes have spacing 0.001220703125 on the padded interval [−3, 7]. All NASA sample knots are reproduced by the piecewise-linear interpolant, and no grid value overshoots its local bracket. The endpoint ramps change the squared integral by at most 3.71 × 10⁻⁸ percent. The initial zero margin is at least 2.99, compared with the screening estimate of 2.0001. At viscosity 0.001, the pure advection and diffusion step limits are 0.00087186853 and 0.00074505806. The combined safety-limited step is 0.00032139625, equivalent to 1.666644 m of propagation in the model.



#### Preliminary solver checks

All three Conda checks returned zero. Phase 0 passed 14/14, Phase 1 passed 13/13, and Phase 2 passed 13/13. The solver accepted the Phase 1 under-track initial condition at the starting plane. The Phase 2 propagation runs used analytical or synthetic verification cases.

| Case | Relative L² error | Maximum absolute error | Maximum error / exact range | Steps | Solver wall time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Traveling shock | 0.00260248 | 0.00580455 | 0.00580455 | 3,121 | 0.213 s |
| Periodic Cole–Hopf | 0.000731859 | 0.0000959520 | 0.000508809 | 2,088 | 0.165 s |
| Periodic conservation | — | — | — | 600 | 0.040 s |

The largest mass drift relative to initial absolute mass was 1.75393 × 10⁻¹⁶. The periodic squared integral declined from 0.926769833 to 0.879206806 over 41 saved planes, with a largest consecutive change of −0.00126825 relative to the initial integral. Positive and negative pulse centroid shifts were −0.09329118 and +0.09329118. The prescribed-boundary one-step interior value matched the hand calculation of 0.3622208, and the increasing trace exercised step reduction. Constant and zero states were preserved exactly.

The solver advanced to each requested coordinate exactly and matched an independently stopped run at a shared output. Maximum combined stability number was 0.8. Both RK stages stayed finite through 5,981 steps across all cases. The three Phase 2 diagnostics were generated and visually inspected. Timing measurements exclude plotting and Conda startup and vary by machine.


For zero boundary or periodic traces the continuum identity follows by multiplying by $2u$ and integrating. The convection and diffusive boundary terms vanish, leaving $d\int u^2\,d\xi/d\sigma=-2\nu\int u_\xi^2\,d\xi$. This decay and cancellation of periodic discrete mass are separate checks. Numerical dissipation contributes to the discrete decay.

## F. Baseline aircraft propagation

At $\nu=0.001$, the 65,537-node runs qualify all four bulk pressure metrics for the 0° and ±30° LM1021 cuts. The ±30° results coincide because both archive cuts contain identical source samples. The comparison uses 32,769-node metrics and the same source interpolation, domain, and output planes. Each percentage is the largest fine-normalized change across the corresponding metric group.

| Roll | σ | Model path (km) | Bulk change | Gradient/width change |
| --- | ---: | ---: | ---: | ---: |
| 0° | 0.25 | 1.296 | 0.518% | 5.563% |
| 0° | 0.50 | 2.593 | 0.513% | 6.839% |
| 0° | 1.00 | 5.186 | 0.370% | 5.676% |
| ±30° | 0.25 | 1.296 | 0.454% | 6.782% |
| ±30° | 0.50 | 2.593 | 0.463% | 5.703% |
| ±30° | 1.00 | 5.186 | 0.451% | 5.459% |

The added refinement reduced the worst under-track bulk change from 0.992% to 0.518%. Its worst front change fell from 12.775% to 6.839%, above the 5% target. Both signatures' gradient and equivalent width remain diagnostics. At 65,537 nodes, the initial estimate $ah/(2\nu)$ was 0.107 under-track and 0.101 off-track. It fell to about 0.059 for both at $\sigma=1$. The 0.0001 case retains its Phase 3 unresolved status and is excluded from the engineering comparison.

### Engineering results

| Roll | Peak overpressure (Pa) | Negative magnitude (Pa) | Peak-to-peak (Pa) | Squared integral (Pa²·s) |
| --- | ---: | ---: | ---: | ---: |
| 0° at σ = 0 | 128.11 | 79.89 | 208.00 | 487.89 |
| ±30° at σ = 0 | 90.59 | 121.15 | 211.74 | 453.33 |
| 0° at σ = 1 | 71.124335 | 47.211684 | 118.336019 | 415.391287 |
| ±30° at σ = 1 | 70.267451 | 47.446113 | 117.713564 | 360.109793 |

From initialization to $\sigma=1$, peak-to-peak pressure decreased by 43.1% under-track and 44.4% off-track. The signatures started with markedly different positive and negative peaks and ended with similar peak-to-peak pressure. The squared pressure integral decreased by 14.9% and 20.6%, respectively, and remained about 13.3% lower off-track than under-track at the final plane. These results describe waveform evolution over 5.186 km from the initialization station in the homogeneous model. The integral is a pressure-history metric in Pa²·s.

The fine integrations used 114,415 steps under-track and 114,721 steps off-track, each taking about 245 s on the test machine. Maximum $C+2r$ was 0.8. The outer 0.5 waveform units on each side had zero amplitude at every saved plane for these runs. The independent enlarged-domain comparison remains the Phase 3 under-track test. [Waveform evolution](../results/figures/phase4_waveforms.png) · [Bulk metrics by distance](../results/figures/phase4_bulk_metrics.png) · [Metric and refinement CSV](../results/tables/phase4_metrics.csv) · [Dimensional waveforms](../results/tables/phase4_waveforms.npz) · [Reproducibility manifest](../results/tables/phase4_manifest.json)

## G. Sensitivity and constrained optimization

### Parameterization and feasibility

Use the padded under-track LM1021 interpolant as the zero-parameter design. Insert exact zero crossings before applying sign-specific amplitudes. A compression gain multiplies positive knots by $1+g_+ W_+$, and an expansion gain multiplies negative knots by $1+g_- W_-$. The Gaussian windows are centered on the original strongest compression and expansion with standard deviation $0.13$ in $\xi$ (19.6 ms). Gains in $[-0.45,0.45]$ redistribute pressure in the neighborhoods of these features.

Fix the padded endpoints and use a monotone piecewise-linear coordinate map with additional anchors at the two original extrema. Move those anchors by $-r\Delta\xi$ and $+r\Delta\xi$, respectively, where $\Delta\xi$ is their original separation. Bounds $r\in[-0.25,0.25]$ allow 50–150% of the original anchor spacing. All other knots follow the map. These are idealized pressure changes with the source sample ordering and signs preserved.

For an original knot $(x_i,u_i)$, let $x_+$ and $x_-$ denote the original extrema coordinates. Define $W_\pm(x)=\exp[-(x-x_\pm)^2/(2w^2)]$, $w=0.13$. Evaluate
$
v_i^+=\max(u_i,0)[1+g_+W_+(x_i)],\qquad
v_i^-=\max(-u_i,0)[1+g_-W_-(x_i)].
$
Interpolate these arrays on warped knots $x_i'=T_r(x_i)$. The map $T_r$ joins endpoint pairs and the two moved extrema-anchors described above.

After shaping, scale the positive and negative parts independently by positive factors $a,b$. For their unsigned areas $A,B$ and squared integrals $E_+,E_-$, solve $aA-bB=M_0$ and $a^2E_+ + b^2E_- = E_0$. Here $M_0$ and $E_0$ are the signed integral and squared integral of the original padded waveform. Then translate by the difference in squared-pressure centroids. The padded support interval is the outer anchor span. The translation preserves signed area, squared integral, and anchor span. All integrals and the centroid are evaluated exactly on the piecewise-linear source. The original design is feasible. Explicitly, write $b=qa+d$, with $q=A/B$ and $d=-M_0/B$. Solve $(E_++E_-q^2)a^2+2E_-qd\,a+E_-d^2-E_0=0$ using the positive admissible root. The resulting signature is $u_i'=av_i^+-bv_i^-$ at $x_i''=x_i'+c_{E,0}-\int x\,u'^2\,dx/E_0$, where $c_{E,0}$ is the original squared-pressure centroid.

Accept relative errors at most $10^{-10}$ for squared integral and padded duration, signed integral error at most $10^{-10}$ times the baseline unsigned area, and squared-pressure centroid error at most $10^{-10}$ times the baseline duration. Cap the recentering shift at $0.12$ in $\xi$ (18.1 ms). Each initial peak magnitude may reach at most 125% of its baseline value, and the initial peak-to-peak pressure must retain at least 85% of baseline. At each marching grid require the sampled squared integral and signed integral to agree with their continuous targets to within 0.5%, using the baseline unsigned area to scale the signed check. These guardrails limit extreme compensating peaks, wholesale source relocation, and grid-dependent input bias. They are fixed before evaluating the propagated objectives.

Also constrain the root-mean-square duration, $[\int (\xi-c)^2u^2\,d\xi/E_0]^{1/2}$, to within 15% of the original. This measures the active part of the waveform even when the outer anchors remain fixed. Three-point Gauss quadrature integrates the fourth-degree segment integrand exactly.

### Search and verification

Minimize peak-to-peak pressure at $\sigma=1$. Enumerate a $5\times5\times3$ lattice with gains $-0.45,-0.225,0,0.225,0.45$ and spacing controls $-0.25,0,0.25$. Evaluate only feasible designs. Compare ranks and six-design overlap at 4,097 and 8,193 nodes, then screen the six finer-grid leaders, two cheaper-grid leaders, and original at 16,385 nodes. Include four additional candidates if rank correlation is below 0.85 or overlap is below four. Compare the top two modified candidates on both 32,769 and 65,537 nodes. Report the best qualified modified design found among these finalists, with the same viscosity, domain, initial constraints, and output planes as the original.

For every bulk metric and each propagated plane, require a fine-normalized grid change below 1%. Test each finalist at the 16,385-node spacing using the domain enlarged from $[-3,7]$ to $[-4.25,8.25]$ and inspect edge amplitudes at 65,537 nodes. Use a normalized boundary tolerance of $10^{-3}$. For each final reduction, add the absolute successive-grid differences of the candidate and original to obtain an uncertainty allowance in the metric's units. Call a change resolved when its magnitude exceeds twice that allowance. The allowance measures numerical sensitivity to this refinement.

Screen compression, expansion, and timing separately using the most extreme feasible lattice point of each sign with the other controls at zero. Compare the original waveform at viscosities 0.001, 0.0015, and 0.002 to probe effective diffusion above baseline. Refine the 0.002 case from 16,385 to 32,769 nodes. All distance comparisons sample $\sigma=0,0.25,0.5,1$.

### Sensitivity, refined candidates and tradeoffs

#### One-factor sensitivity

The following endpoint values are exploratory at 16,385 nodes and $\sigma=1$. Every row changes one parameter, with the remaining controls held at the original design and baseline viscosity. The $-0.45$ compression-only design failed the initial feasibility checks, so the sweep uses the next feasible negative compression setting, $-0.225$. All profiles preserve the same continuous squared integral, signed area, padded duration, and squared-pressure centroid. [Waveform families](../results/figures/phase5_waveform_families.pdf) · [Sensitivity figure](../results/figures/phase5_sensitivity.pdf) · [Sensitivity CSV](../results/tables/phase5_sensitivity.csv)

| Case | Positive (Pa) | Negative magnitude (Pa) | Peak-to-peak (Pa) | Squared integral (Pa²·s) |
| --- | ---: | ---: | ---: | ---: |
| Original | 70.85 | 46.69 | 117.55 | 413.65 |
| Compression $-0.225$ | 70.60 | 47.34 | 117.94 | 412.33 |
| Compression $+0.45$ | 78.27 | 45.04 | 123.31 | 402.88 |
| Expansion $-0.45$ | 71.79 | 39.08 | 110.86 | 417.49 |
| Expansion $+0.45$ | 70.08 | 49.10 | 119.19 | 407.85 |
| Spacing $-0.25$ | 72.62 | 49.71 | 122.33 | 424.80 |
| Spacing $+0.25$ | 75.16 | 43.91 | 119.07 | 403.17 |
| Viscosity 0.0015 | 70.30 | 45.37 | 115.67 | 409.33 |
| Viscosity 0.002 | 69.86 | 44.18 | 114.04 | 404.95 |

The negative expansion gain lowered the negative pressure magnitude substantially at the endpoint. Increasing compression gain raised peak-to-peak pressure while lowering the squared integral. Increasing spacing raised the positive peak and lowered the negative magnitude. The competing changes explain why selecting on one pressure statistic can favor a different design from selecting on another. The distance series shows the substantial reduction in the original's peak-to-peak pressure over the first 1.296 km and smaller reductions over the later sampled intervals.

The separate viscosity case at 0.002 qualified with a maximum 0.772% bulk change from 16,385 to 32,769 nodes. At 32,769 nodes its final positive peak, negative magnitude, peak-to-peak and squared integral were 69.96 Pa, 44.47 Pa, 114.43 Pa and 406.09 Pa²·s. They were 1.50%, 5.47%, 3.08% and 2.10% lower than the original at viscosity 0.001 on that same grid. This quantifies sensitivity to the effective coefficient. The 0.0015 case remains exploratory. Both mitigation finalists use 0.001.

### Search and verification

Of 75 discrete designs, 52 passed the initial constraints. Rankings at 4,097 and 8,193 nodes gave Spearman $\rho=0.9916$ and identical top-six membership. The six leaders and original advanced to 16,385 nodes. D32 $(0,-0.45,0)$ and D21 $(-0.225,-0.225,+0.25)$ advanced to 32,769 and 65,537 nodes. The two fine runs took 114,541 and 114,323 steps, approximately 254 and 237 solver seconds, respectively. Each was estimated at under 7.81 billion node-steps. The study needed about 10.6 minutes of accumulated solver time including both extended-domain tests and excluding previously verified baseline runs. The validated integration cache supports regeneration of the reports without repeating those integrations. [Search landscape](../results/figures/phase5_optimization_landscape.pdf) · [Search history](../results/figures/phase5_optimization_history.pdf) · [All designs, constraints and initial peaks](../results/tables/phase5_designs.csv)

The two finalists passed the 1% bulk threshold at each propagated plane, with worst changes of 0.570% for D32 and 0.463% for D21. The original's corresponding gap was 0.518%. The 16,385-node aligned enlarged-domain comparisons and the fine-grid outer padding met the $10^{-3}$ normalized boundary threshold. All integrations used the verified adaptive stability controller with maximum $C+2r=0.8$. The independent pressure-array check reproduced the four bulk metrics on every saved production plane.

| Final design | Peak-to-peak at 32,769 nodes (Pa) | Peak-to-peak at 65,537 nodes (Pa) | Reduction (%) | Grid allowance (percentage points) |
| --- | ---: | ---: | ---: | ---: |
| Original | 118.066 | 118.336 | — | — |
| D32 | 111.426 | 111.728 | 5.584 | 0.484 |
| D21 | 111.866 | 112.129 | 5.245 | 0.451 |

D32 has the lowest measured final peak-to-peak pressure of the tested finalists. Its 6.608 Pa reduction exceeds twice the 0.572 Pa combined grid-difference allowance. The two finalists differ by 0.401 Pa on the fine grid, smaller than the sum of their individual grid changes (0.565 Pa). The reduction relative to the original is resolved for both, while the ordering between them is numerically close. The search establishes the best measured qualified candidate among the tested designs. [Verification figure](../results/figures/phase5_optimization_verification.pdf) · [Grid and uncertainty CSV](../results/tables/phase5_verification.csv) · [Boundary comparison CSV](../results/tables/phase5_boundary.csv)

### Engineering comparison at 5.186 km

| Final metric | Original | D32 | D32 change | D21 | D21 change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Positive peak (Pa) | 71.124335 | 72.017911 | 1.26% increase | 69.555784 | 2.21% reduction |
| Negative magnitude (Pa) | 47.211684 | 39.709795 | 15.89% reduction | 42.573269 | 9.82% reduction |
| Peak-to-peak (Pa) | 118.336019 | 111.727706 | 5.58% reduction | 112.129054 | 5.25% reduction |
| Squared integral (Pa²·s) | 415.391287 | 419.249058 | 0.93% increase | 404.890446 | 2.53% reduction |

Propagation of the original alone reduced peak-to-peak pressure from 208.00 to 118.34 Pa, a 43.11% drop. The 6.61 Pa difference between the propagated original and D32 is the additional effect of source shaping. D32's continuous source has an initial positive peak of 130.56 Pa and peak-to-peak pressure of 189.89 Pa, compared with 128.12 Pa and 208.03 Pa for the original. Their continuous initial squared integral (487.886 Pa²·s), signed integral (1.91887 Pa·s), padded duration (0.49714 s) and squared-pressure centroid (0.10578 s) match. D32's RMS duration is 5.16% longer, and recentering moves its knots by 0.780 ms.

D32 weakens the localized aft expansion and redistributes negative pressure into the surrounding region and tail. Its integrated negative magnitude initially increases from 3.993 to 4.106 Pa·s while its deepest initial excursion becomes shallower. The positive peak stays slightly higher throughout propagation. With characteristic speed $-u$, the negative extreme moves toward later retarded time, and weakening it reduces that migration. At the final plane its trough is at 0.222 s, compared with 0.231 s for the original. A shallower trough accounts for the peak-to-peak reduction. The squared integral responds to the whole pressure history, including the tail. Its higher final value for D32 at matched initial squared integral indicates less cumulative loss in the computed waveform. The homogeneous PDE dissipates squared pressure through gradients, and the Rusanov discretization also contributes dissipation. D21 provides a different tradeoff, reducing all four reported metrics with a slightly higher measured peak-to-peak pressure than D32.

These results apply to idealized source signatures propagated along the homogeneous model path. The pressure modifications have no aircraft geometry mapping. Front shape is a qualitative diagnostic, and the unresolved 0.0001 viscosity is outside the engineering comparison. [Propagated waveforms](../results/figures/phase5_optimized_propagation.pdf) · [Metric comparison](../results/figures/phase5_metric_comparison.pdf) · [Propagation metrics](../results/tables/phase5_propagation.csv) · [Source knots](../results/tables/phase5_source_knots.csv) · [Saved dimensional waveforms](../results/tables/phase5_waveforms.npz) · [Provenance](../results/tables/phase5_manifest.json)

The seven Phase 5 figures are also available as PNGs with identical base names under `results/figures/`.

## H. Engineering conclusions

1. **Natural propagation.** The original under-track pressure range fell 43.11% from 208.00 Pa to 118.336019 Pa over 5.186 km. Positive and negative extrema and the squared pressure integral also fell. The off-track traces began with a larger negative magnitude and reached a similar final range.
2. **Most influential shape change.** Reducing the strongest local negative expansion while preserving initial signed area and squared pressure yielded a shallower propagated trough. Timing alone produced competing changes in the two extrema. The effective-viscosity study separately confirmed damping of the model's bulk metrics.
3. **Additional mitigation and uncertainty.** D32 changed the propagated range by 6.608312 Pa, a 5.584% reduction with a 0.572 Pa combined grid allowance. D21 reduced the range by 5.245% and reduced the other three metrics, making it a balanced design choice if positive peak and squared integral matter. The difference between finalists is smaller than their combined grid changes. These are qualified findings within the investigated design space.
4. **Scope.** The effective viscosity is a model coefficient with no measured absorption calibration. Sparse tails and the CFD reference pressure introduce input uncertainty. The unresolved steep-front metrics and low-viscosity case are excluded from quantitative conclusions. Geometry, realistic atmospheric stratification and winds, geometric spreading, reflection, turbulence and molecular relaxation fall outside the homogeneous model. The results concern pressure histories on the modeled path. Ground pressure, perceived loudness and physically realizable aircraft changes require additional models and evidence.

## I. Grading-rubric evidence

The supplied rubric totals 100 points plus up to 3 GitHub bonus points. This table maps evidence to the rubric. Grading remains with the course staff.

| Criterion | Required evidence and completed work | Include in the LaTeX report | Remaining responsibility |
| --- | --- | --- | --- |
| Technical premise (22) | A–C define an aerospace question, NASA LM1021 data, an acoustic model and physical scales. Data are authenticated by SHA-256. | Explain sonic boom formation, practical motivation, benchmark and model scope. Include the dimensional-to-nondimensional derivation. | Check scope and citations against the assignment. |
| Numerical method (22) | D derives the conservative Rusanov residual, centered diffusion, SSPRK2 and combined stability restriction. The implementation is in [solver.py](../src/solver.py) and [model.py](../src/model.py). | Present fluxes, stages, Taylor orders, stability proof, numerical viscosity, and pseudocode. | Compare terminology and expectations with the actual AE 370 notes. |
| Correct implementation (22) | E gives independent exact solutions, mass and stability regressions, norm definitions, 0.9943/0.9410 spatial and 2.0078 temporal L² orders, and mesh and boundary studies. | Include exact-solution and convergence figures, acceptance criteria and qualification tables. Explain same-grid temporal references. | Review which numerical diagnostics the rubric expects in the main text. |
| Engineering results (22) | F–H report baseline roll propagation, one-factor sensitivity, feasible optimization and grid-qualified finalists with adverse tradeoffs and uncertainty. | Present baseline attenuation separately from mitigation. Compare D32 and D21 with dimensional metrics, uncertainty and limitations. | Teammates should independently interpret and defend the conclusions. |
| Group contributions (6) | Section 6 of the [final report](../report/main.pdf) records the four confirmed technical roles and equal shares. | Attribute each member's actual technical work and its evidence, such as derivation review, validation, sensitivity interpretation or reproducibility review. | Each member must make and document a qualifying technical contribution. Confirm the authors' account before submission. |
| Reproducibility (6) | K provides a clean rebuild, quick checks, a verified input archive, dependencies, tables, waveforms and hashes. | Provide instructions, validated versions, commands and an accessible repository location. | Confirm that teammates and graders can access the intended repository. |
| Organized GitHub repository (up to 3) | The workspace contains organized code, documentation, results and Git attributes for hash-covered files. | Cite the final repository and commit once published. | Review, stage, commit, publish and confirm access manually. |

Disclose the use of generative AI throughout **ideation, implementation, verification, and documentation** in the LaTeX report. Describe how teammates reviewed or supplemented the work and take responsibility for the final report. Use evidence when recording contributions.

## J. Report-writing guide

| Report section | Equations, derivations and tables | Figures and takeaway | Reference here |
| --- | --- | --- | --- |
| Abstract and introduction | State the three research questions, main results and scope. | Summarize the additional peak-to-peak reduction and the tradeoff between finalists. | A, H |
| Benchmark, model and scaling | Include flight data, source units, coordinate and pressure conversions, all scales, dimensional conservation law, and complete nondimensional IBVP. | An optional near-field roll figure shows input shapes. Distinguish extraction radius, cruise altitude and modeled path length. | B, C |
| Numerical method | Derive face flux and residual, centered diffusion, two SSPRK stages, Taylor orders, stability restriction, and artificial viscosity. | Use pseudocode or a compact algorithm table. Discuss explicit cost and boundary-stage handling. | D |
| Verification and convergence | Derive both exact solutions, norms, separate refinements and dissipation. Include measured error and convergence tables. | Use analytical comparison and both convergence figures. Include the bulk-grid table and explain unresolved fronts. | E |
| Baseline propagation | Define extrema, pressure range and squared integral. Give the original initial and final metrics and grid changes. | Show roll waveform evolution and natural attenuation. | F |
| Sensitivity and mitigation | Define the design vector, source constraints, objective and grid allowance. Table the two finalists and original with pressure units. | Show sensitivity, final waveform changes and uncertainty. Distinguish exploratory sweeps from qualified results. | G |
| Discussion and conclusion | Answer the research questions and state numerical and physical limitations. | Explain why D32 and D21 favor different criteria. Include course alignment, contributions, AI disclosure and reproducibility. | H–L |

### Essential figure captions

1. [Analytical verification](../results/figures/phase3_analytical_verification.pdf). Independent periodic Cole–Hopf and traveling-shock solutions compared with Rusanov–SSPRK2 at their verification end planes. Lower panels show signed pointwise error.
2. [Spatial convergence](../results/figures/phase3_spatial_convergence.pdf). Spatial refinement under suppressed time error for smooth periodic and viscous traveling-shock solutions. Fitted L² orders are 0.9943 and 0.9410.
3. [Temporal convergence](../results/figures/phase3_temporal_convergence.pdf). Fixed-grid step refinement against a finer same-grid SSPRK2 reference on the same spatial operator. The L² slope is 2.0078.
4. [Baseline aircraft waveforms](../results/figures/phase4_waveforms.pdf). Pressure at four propagation planes for the under-track and identical ±30° source cuts. Curves use 65,537 nodes and effective viscosity 0.001 in the homogeneous model.
5. [One-factor sensitivity](../results/figures/phase5_sensitivity.pdf). Relative bulk-metric changes for individually changed shaping controls, effective viscosity and model path length at 16,385 nodes. These curves screen trends at a common exploratory resolution.
6. [Original and D32 propagation](../results/figures/phase5_optimized_propagation.pdf). Matched-constraint original and D32 pressure histories at four planes. The weaker expansion trough persists to the final plane while the positive peak remains slightly higher.
7. [Finalist verification](../results/figures/phase5_optimization_verification.pdf). Bulk changes between 32,769 and 65,537 nodes and final reductions relative to the original. Error bars represent the combined successive-grid allowance. Both peak-to-peak reductions exceed the allowance.

Use the metric table or [comparison bars](../results/figures/phase5_metric_comparison.pdf) for dimensional values. Supplementary figures cover initial interpolation, conservation, boundary independence, low-viscosity resolution, the design lattice and search history. See the [complete artifact index](../results/README.md).

### Bibliography and data attribution

- NASA workshop, [Lockheed Martin 1021 Propagation](https://lbpw.larc.nasa.gov/sbpw2/propagation/lm1021/) and [Propagation case instructions](https://lbpw.larc.nasa.gov/sbpw2/propagation/). Cite the data provenance and README in B for individual files.
- Morgenstern, Norstrud, Sokhey, Martens and Alonso, *Advanced Concept Studies for Supersonic Commercial Transports Entering Service in the 2018 to 2020 Period*, NASA CR-2013-217820, 2013. [NASA record](https://ntrs.nasa.gov/citations/20130010174)
- Morgenstern, Buonanno and Marconi, *Full Configuration Low Boom Model and Grids for 2014 Sonic Boom Prediction Workshop*, AIAA 2013-647. [Cited by the NASA workshop](https://lbpw.larc.nasa.gov/sbpw2/propagation/lm1021/)
- Lonzaga et al., *PCBoom Version 7 Technical Reference*, 2022. Use §3.3 for the weakly nonlinear phase-speed and absorption context. [NASA record and report](https://ntrs.nasa.gov/citations/20220007177)
- Rallabhandi, Nemec and Aftosmis, *Recent Enhancements to Modeling Sonic Boom Propagation using Augmented Burgers’ Equation*, 2023. Use §II for augmented Burgers modeling context and the comparison with conservative propagation algorithms. [NASA record](https://ntrs.nasa.gov/citations/20230005332)
- Anderson, Aftosmis and Nemec, *Cart3D Simulations for the Second AIAA Sonic Boom Prediction Workshop*, 2017. Use §II, Eq. (1), Fig. 3 and §IV.B. [NASA bibliographic record](https://ntrs.nasa.gov/citations/20170011145)
- *U.S. Standard Atmosphere, 1976*. [NASA record](https://ntrs.nasa.gov/citations/19770009539)
- Jäschke, Graziani, Petrosino, Glorioso and Gollnick, *Comparison of Prediction Models for Sonic Boom Ground Signatures Under Realistic Flight Conditions*, Aerospace 11(12), 962, 2024. Use §2.1.2 for the augmented Burgers sign and diffusion comparison. [Publisher record](https://www.mdpi.com/2226-4310/11/12/962)
- Lonzaga, *An exact solution of an augmented Burgers equation and amplitude-dependent acoustic propagation speed*, 2022, slides 3–10. [NASA record](https://ntrs.nasa.gov/citations/20220009972)

## K. Reproduction and artifact validation

Clone the repository or obtain the complete workspace, including the archived NASA inputs. From the repository root in Windows PowerShell use Python 3.11. The recorded rebuild used Python 3.11.18, NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.11.2.

```powershell
conda create -n sonic_boom python=3.11
conda run -n sonic_boom python -m pip install -r requirements.txt
conda run -n sonic_boom python run_all.py
conda run -n sonic_boom python run_all.py --check
conda run -n sonic_boom python run_all.py --force
```

Skip environment creation if it already exists. For the exact versions observed above, install `numpy==2.4.6 scipy==1.17.1 matplotlib==3.11.2` in that environment. The default command runs all inexpensive checks, reuses validated studies, rebuilds missing or stale stages in dependency order, and generates the final summary and inventory. `--force` starts with an empty staging directory and recomputes all numerical studies. Both modes validate the staged outputs before installing them. `--check` verifies the published summary and hashes, runs Phase 0–2 in a temporary workspace, and checks the saved Phase 3–5 outputs without expensive integrations. Failures return a nonzero exit code. The only optional local cache holds checksummed integrations keyed by numerical dependencies, source arrays, solver controls, and the runtime. Its absence does not affect reproducibility.

For an individual study, run its script in the same environment. `check_setup.py`, `check_model.py` and `check_solver.py` regenerate their diagnostics. `check_convergence.py`, `check_aircraft.py` and `check_optimization.py` use `--full` to regenerate their figures and tables or no flag to validate existing outputs. Regenerate affected studies in that order. Use `run_all.py` afterward to refresh the final summary and inventory. The integrated commands work even if `results/figures/` and `results/tables/` are absent from the checkout.

Figures are PDF and high-resolution PNG. CSV files contain the source knots, reference and error values, grid and boundary comparisons, propagated metrics, sensitivity groups and design candidates. The pressure NPZ archives include axes and waveform arrays for independent verification. `summary.csv` is generated from the archived numerical artifacts, with independent regressions and piecewise-linear pressure quadrature. A mismatch in an input or output hash identifies a stale or damaged result. Full rebuilds can change PDF metadata and timing fields. Compare scientific table values and waveforms across environments.

## L. Status and audit

Phases 0–5 and the combined Phase 6–7 consolidation cover data acquisition, formulation, solver implementation, analytical and numerical verification, baseline modeling, constrained mitigation and reproducibility. Qualification applies to the four bulk metrics on the tested baseline and candidate grids. The [final report](../report/main.pdf) includes the course references, technical contributions and AI acknowledgment. The [standalone source](../report/overleaf/main.tex) contains its figures and bibliography.

### Original study regeneration and validation

The complete forced rebuild in the `sonic_boom` environment took **1,133.64 s (18 min 53.64 s)**. Phase 3 took 92.45 s, Phase 4 took 479.30 s, and Phase 5 took 548.76 s, including each script's validation. The remaining time covered setup and solver regressions, independent audit, and publication of the verified artifacts. This run started with no study outputs or integration cache in its staging directory. Both 65,537-node baseline cases and both 65,537-node finalists were recomputed.

| Check | Outcome |
| --- | --- |
| NASA archive and environment | 14/14, all five file sizes and SHA-256 values matched |
| Model and input representation | 13/13 |
| Solver and conservation regressions | 13/13, maximum combined stability number 0.8 |
| Independent solutions and convergence | Zero mandatory failures, with separate unresolved low-viscosity diagnostic |
| Baseline aircraft runs | Bulk and provenance checks passed for all reported rolls |
| Constrained optimization | 12/12, with both finalists qualified and a resolved improvement over the original |
| Final audit | Independent convergence refits, pressure quadrature, grid allowances, and generated-file inventory passed |

The code review confirmed the conservative sign, diffusion stencil, two stage updates, boundary enforcement, amplitude-based stability controller, and independent time integration. The mathematical review checked dimensional units, nondimensionalization, exact-solution signs, constraints and comparison scales. Repository changes focused on reproduction, input dependency coverage, report figures and documentation. The verified model, optimization objective, constraints and solver remain the same.

The cold rebuild matched the scientific fields in all 15 previous CSVs exactly, excluding timing fields. Every array in the two previous NPZ archives was byte-identical. The saved-result check immediately after the cold rebuild passed in 15.37 s. A final provenance refresh added the Phase 3 boundary table as an explicit Phase 5 input because its padding measurement is reused there. The default command rebuilt the affected artifacts in 55.03 s using validated integrations. The subsequent saved-result check passed in 16.91 s with the same scientific results.

In disposable repository copies, validation returned nonzero for a missing PDF, a corrupted PDF, and a changed model dependency. All essential report figures were inspected as rendered PDFs. The indexed publication set contains 25 PDF and PNG pairs, 16 CSVs, two NPZ archives and four manifests.

### Integrated validation

The source knot check now enforces the same shape and an absolute tolerance of eight times machine epsilon with zero relative tolerance. Run `python check_report.py` from the repository root to test this comparison, the periodic solver, saved histories and finalist tradeoffs. The check accepts a roundoff sized difference and rejects a changed, missing or reordered knot. The stored artifact hashes remain exact.
