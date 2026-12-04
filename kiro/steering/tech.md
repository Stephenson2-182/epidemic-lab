# Tech Steering — Epidemic Lab

## Stack
- Python 3.12 on Windows (existing environment).
- GUI: PySide6, matplotlib QtAgg backend (`FigureCanvasQTAgg`).
- Numerics: numpy, scipy (`odeint` for ODEs, `scipy.optimize.minimize` SLSQP).
- Tests: pytest via `py -m pytest`.
- Package management: `py -m pip`; install only with user approval.

## Numerical conventions
- One shared piecewise simulator (`simulation.simulate_piecewise`): rtol=atol=1e-9, integer-aligned interval edges, used by both the app and the optimizer.
- Uncontrolled run = piecewise integration with u = 0 (same grid/tolerances for comparability).
- Constant strategy: u = min(budget/days, u_max).

## Qt rules
- All widget updates on the main thread; workers (QThread) only compute and emit via signals.
- Busy status is indeterminate — never display fabricated progress percentages.
- No cancel button in the prototype (documented decision).
- Figures are built on `matplotlib.figure.Figure` directly (no pyplot global state), never call plt.show().

## Environment
- After installation the app must run with the network disabled.
- requirements.txt pins tested versions.
