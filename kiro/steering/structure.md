# Structure Steering — Epidemic Lab

## Module layout
- `model.py` — SIR ODEs (plain + controlled). Do not change.
- `simulation.py` — shared piecewise simulator, `run_sir_simulation` (uncontrolled), `run_controlled_simulation`.
- `optimization.py` — SLSQP optimizer over piecewise-constant u; uses `simulation.simulate_piecewise`.
- `analysis.py` — indicators (R0, peak, final size, attack rate, person-days, prevented infections, effort) and `constant_intervention_u`.
- `visualization.py` — figure factory functions returning (fig, ax); no pyplot, no plt.show.
- `app.py` — PySide6 desktop application (entry point: `python app.py`).
- `tests/` — pytest suites per module.
- `.kiro/specs/` — approved specification.
- `.kiro/steering/` — these steering files.

## Code rules
- Every module is wired into the app; no orphaned code.
- Tests run after each task; failures are fixed before proceeding.
- Windows shell is PowerShell: use `;` not `&&`, never `%VAR%` syntax.
