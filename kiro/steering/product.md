# Product Steering — Epidemic Lab

## What this is
Epidemic Lab is a scientific **offline desktop application** for SIR epidemic simulation and constrained intervention optimization, built with PySide6 and Matplotlib.

## Hard constraints
- Works entirely offline: no network calls, no web servers, no external APIs, no cloud, no Streamlit.
- Preserve the SIR mathematical formulation exactly:
  dS/dt = -beta*(1-u)*S*I; dI/dt = beta*(1-u)*S*I - gamma*I; dR/dt = gamma*I
  (unnormalized transmission; R0 = beta*S0/gamma).
- Preserve the SLSQP optimization algorithm, objective scaling, and settings (maxiter=500, ftol=1e-10, eps=1e-5) unless a verified, test-exposed bug requires correction; document any fix.
- No new dependencies beyond PySide6, numpy, scipy, matplotlib, pytest.

## Reference scenario (defaults and regression baseline)
S0=9990, I0=10, R0=0, beta=0.00004, gamma=0.2, days=100, budget=30, u_max=0.8, interval=7, intervention_cost=100.
Expected: uncontrolled peak ≈ 1538.84; constant u=0.3 peak ≈ 460.78; optimized peak ≈ 519.67; budget used ≈ 30; success=True.

## Scientific honesty rules
- Compare OBJECTIVE VALUES between strategies, not infection peaks. The optimized strategy may have a higher peak than the constant one while being better on the objective.
- Never claim global optimality (SLSQP is a local method).
- Optimizer failure must be visible in the UI (success flag + message), never hidden.

## Indicator definitions
- New infections = S_initial - S_final
- Cumulative infections = I_initial + S_initial - S_final
- Attack rate = (S_initial - S_final) / (S_initial + I_initial + R_initial) — denominator is the initial total population
- Intervention effort = sum(u_i * width_i) (person-days-equivalent intervention budget consumption)
