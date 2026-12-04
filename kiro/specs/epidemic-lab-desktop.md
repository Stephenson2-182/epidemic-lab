# Specification — Epidemic Lab Desktop (PySide6)

Status: Approved. Approved plan executed with corrections from the user (mathematical consistency, reference scenario, indicator definitions, no budget line on schedule chart, objective-value comparison, dashboard polish, execution rules).

## Problem Statement

The existing project has a correct SIR math core (model.py, optimization.py) but: simulation.py lacks `run_sir_simulation` (verified bug — app crashes), inconsistent integration precision between optimizer and simulator, a Streamlit UI (violates the offline desktop constraint), duplicate/dead code in analysis.py, empty tests, empty README/requirements. Deliverable: an offline PySide6 desktop app simulating SIR dynamics and comparing three intervention strategies (uncontrolled, budget-matched constant, budget-constrained optimized) with scientific graphs, indicators, and PNG/CSV export.

## Mandatory Mathematical Context (user-verified)

- Unnormalized transmission model (do NOT normalize or "fix"):
  - dS/dt = -beta*(1-u)*S*I
  - dI/dt = beta*(1-u)*S*I - gamma*I
  - dR/dt = gamma*I
- Therefore R0 = beta*S0/gamma. With the reference scenario this is 0.00004*9990/0.2 = 1.998.
- Reference demonstration scenario (app defaults and regression baseline):
  S0=9990, I0=10, R0_init=0, beta=0.00004, gamma=0.2, days=100, budget=30, u_max=0.8, interval=7, intervention_cost=100.
- Expected reference results (numerical tolerances, not exact equality):
  - Uncontrolled peak infections ≈ 1538.84
  - Budget-matched constant: u = min(budget/days, u_max) = 0.3, peak ≈ 460.78
  - Optimized peak ≈ 519.67 (may exceed the constant peak — compare OBJECTIVE VALUES, not peaks; never claim global optimality)
  - Optimized budget used ≈ 30; optimization success = True
- Constant strategy: u_const = min(budget/days, u_max) applied every day (fair budget-matched comparison).

## Environment

- Windows, existing Python 3.12 environment. Use `py -m pip` and `py -m pytest`.
- Installed: numpy 2.4.6, scipy 1.17.1, matplotlib 3.10.9. To install (with user approval): PySide6, pytest.
- requirements.txt pins the tested versions. App runs entirely offline after installation.
- No new dependencies beyond PySide6/numpy/scipy/matplotlib/pytest. No Streamlit, no network calls, no web servers, no cloud.

## Core Rules

- Preserve the SIR formulation (model.py) exactly.
- Preserve the optimization algorithm: SLSQP; objective = (trapezoid integral of I + intervention_cost * sum(u^2 * widths)) / (N*days); budget inequality constraint (budget - dot(u, widths))/days >= 0; bounds [0, u_max]; maxiter=500, ftol=1e-10, eps=1e-5; initial guess full(m, min(u_max, budget/days)); fallback to the initial guess with success=False on failure. Objective scaling and SLSQP settings unchanged.
- Unify integration: one shared piecewise simulator, rtol=atol=1e-9, integer-aligned interval edges (round/validate), used by both app and optimizer.
- Optimizer failure must be visible in the UI (success flag + message), never hidden.

## Indicators (separate, clearly labeled)

- New infections: S_initial - S_final
- Cumulative infections: I_initial + S_initial - S_final
- Peak infections; Peak day
- Infectious person-days (integral of I over time)
- Infections prevented relative to the uncontrolled baseline
- Intervention effort (dot(u, widths))
- Objective function value
- R0 = beta*S0/gamma
- Attack rate = (S_initial - S_final) / (S_initial + I_initial + R_initial), i.e., fraction of the initial total population. Denominator documented in UI tooltip and README.

## UI/UX Requirements

- PySide6 QMainWindow, professional scientific dashboard: consistent visual identity, clear parameter units, readable graphs, professional typography, intuitive controls.
- Left parameter panel (S0/I0/R0 spinboxes in individuals; beta in 1/(person*day) with 1e-6 precision to accommodate 0.00004; gamma in 1/day; duration in days).
- Collapsible "Optimization Settings" section (budget, u_max, interval, intervention cost) with reference-scenario defaults.
- Three matplotlib canvases (QtAgg): strategy comparison (I(t) for three strategies), intervention schedule (step plot of optimized u per interval; NO budget line — units differ), full dynamics (S/I/R). Budget usage as a numeric indicator / progress bar in the UI.
- Optimization runs in a QThread; indeterminate busy status (no fabricated percentages); Run disabled while a worker is alive; errors via message box; no cancel button (documented decision).
- Run computes uncontrolled + constant synchronously (fast); optimization in the worker; on finish, all three strategies, schedule, and full indicators (success/message, budget used, objective).
- Export (secondary priority): Save figure as PNG (QFileDialog, 200 dpi); export per-strategy trajectories (day, S, I, R) and the intervention schedule (interval start/end, u) as CSV using csv/numpy only.

## Deliverables

- This specification (.kiro/specs/epidemic-lab-desktop.md).
- .kiro/steering/ instructions (product.md, tech.md, structure.md).
- README.md: overview, install, run (python app.py), math formulation, optimization method and budget semantics, indicator definitions with attack-rate denominator, known limitations (no cancellation, integer interval alignment, no global-optimality claim).

## Task Breakdown (summary)

1. Spec + steering + environment setup.
2. Simulation core fix (shared piecewise simulator; run_sir_simulation uncontrolled; controlled delegates) + tests, incl. reference regression (uncontrolled peak ≈ 1538.84, ~1% tolerance).
3. Analysis module: indicators + constant_intervention_u; regression constant peak ≈ 460.78.
4. Optimization regression validation: budget ≤ budget+1e-6; optimized objective ≤ constant objective; optimized peak ≈ 519.67; budget used ≈ 30; success=True; failure path.
5. Visualization: plot_strategy_comparison, plot_intervention_schedule (no budget line), plot_full_dynamics; Figure objects, no pyplot global state; PNG smoke tests.
6. PySide6 shell: parameter panel with units, collapsible optimization settings, three canvases, indicator panel, status bar, validation. UI only.
7. Wire uncontrolled + constant simulations synchronously; two-strategy comparison; indicators.
8. QThread optimization worker; busy status; full three-strategy comparison; optimized peak ≈ 519.67 expected.
9. Export: PNG per canvas (200 dpi); CSV trajectories + schedule; tests.
10. Offline verification (no requests/urllib/http/socket/streamlit), polish, README.

## Process Rules

- `py -m pip` / `py -m pytest` on the existing Windows environment.
- Approval before installs or destructive operations.
- Test each component before proceeding; no orphaned code; every task wired into the app.
- Priorities: environment → math corrections/validation → PySide6 UI → simulation+optimization integration → three-strategy comparison + indicators → offline testing → export + polish.
