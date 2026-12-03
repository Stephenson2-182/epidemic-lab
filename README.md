# Epidemic Lab — The Outbreak Protocol

<p align="center"><img src="assets/logo.png" alt="Epidemic Lab — The Outbreak Protocol" width="700"></p>

**Simulate. Understand. Control.**

Offline scientific desktop application for SIR epidemic simulation and constrained intervention optimisation. Built with PySide6 and Matplotlib for Kiroween 2026, and extended to include parameter estimation, spatial epidemic simulation and forecasting.

## Inspiration and features

The Halloween-inspired crimson interface evokes a classified biological containment laboratory. Behind the visual identity is a scientific decision-support prototype for exploring epidemic dynamics and allocating limited intervention resources.

| Module | Purpose |
|---|---|
| SIR Control | Compare uncontrolled, constant and optimised intervention strategies. |
| Pathogen Calibration | Estimate transmission and recovery parameters from historical SIR observations and forecast future trajectories. |
| Outbreak Network | Simulate epidemic propagation between configurable populations connected by mobility links. |
| Spatial Forecast | Estimate shared parameters from multi-node observations and forecast spatial epidemic dynamics. |

---

## Installation

```powershell
py -m pip install -r requirements.txt
```

No internet connection is required after installation.

## Running the application

```powershell
py main.py
```

## Running the tests

```powershell
py -m pytest -v
```

Run from the project root. This discovers tests in the root and in `tests/`, if present.

---

## Mathematical model

The SIR model uses **unnormalized transmission**:

```
dS/dt = -β (1-u) S I
dI/dt =  β (1-u) S I - γ I
dR/dt =  γ I
```

where S, I, R are **individuals** (not fractions), so β has units of 1/(person·day). The basic reproduction number is:

```
R₀ = β S₀ / γ
```

The intervention intensity u ∈ [0, u_max] reduces effective transmission by the factor (1 − u). u = 0 is uncontrolled; u = 1 would halt all transmission.

---

## Intervention strategies

| Strategy | Definition |
|---|---|
| **Uncontrolled** | u(t) = 0 for all t |
| **Constant** | u(t) = min(budget / days, u_max) — budget-matched constant |
| **Optimized** | Piecewise-constant u on 7-day intervals (default), chosen by SLSQP |

### Optimization problem

Minimise:

```
J(u) = [ ∫₀ᵀ I(t) dt  +  c · Σᵢ uᵢ² · Δtᵢ ] / (N · T)
```

subject to:

```
Σᵢ uᵢ · Δtᵢ ≤ budget        (total intervention budget)
0 ≤ uᵢ ≤ u_max              (intensity bounds)
```

**No global-optimality claim.** SLSQP is a local gradient-based method. The objective values of the three strategies are shown for direct comparison.

---

## Scientific indicators

| Indicator | Definition |
|---|---|
| New infections | S(0) − S(T) |
| Cumulative infections | I(0) + S(0) − S(T) |
| Attack rate | (S(0) − S(T)) / N₀, where N₀ = S(0) + I(0) + R(0) is the **initial total population** |
| Peak infections | max I(t) |
| Peak day | argmax I(t) |
| Infectious person-days | ∫₀ᵀ I(t) dt |
| Infections prevented | (baseline new infections) − (strategy new infections) |
| Intervention effort | Σᵢ uᵢ · Δtᵢ (budget consumed) |
| Objective value (unnormalized reported cost) | ∫I dt + c·Σuᵢ²·Δtᵢ = N·T·J(u) |

---

## Default reference scenario

| Parameter | Value |
|---|---|
| S₀ | 9 990 |
| I₀ | 10 |
| R₀(init) | 0 |
| β | 0.000 04 1/(person·day) |
| γ | 0.2 1/day |
| Duration | 100 days |
| Budget | 30 u·days |
| u_max | 0.8 |
| Interval | 7 days |
| Cost coeff. | 100 |
| R₀ | 1.998 |

Expected results: uncontrolled peak ≈ 1538.84 (day 34); constant (u = 0.3) peak ≈ 460.78 (day 67); optimised peak ≈ 519.67, budget used ≈ 30, success = True.

These are reference simulation results, not clinical outcomes. The optimised peak can exceed the constant-strategy peak because the objective minimises infectious person-days and intervention cost, not peak infections directly.

---

## Parameter estimation and forecasting

Nonlinear least squares estimates β and γ by comparing simulated SIR trajectories with historical observations. Root mean squared error (RMSE) measures fit quality. Forecasts start from the last observed state.

## Spatial epidemic model

Each node has its own SIR state. Symmetric mobility couples the populations through diffusion:

```
dSᵢ/dt = -β Sᵢ Iᵢ + Σⱼ Mᵢⱼ(Sⱼ − Sᵢ)
dIᵢ/dt =  β Sᵢ Iᵢ − γ Iᵢ + Σⱼ Mᵢⱼ(Iⱼ − Iᵢ)
dRᵢ/dt =  γ Iᵢ + Σⱼ Mᵢⱼ(Rⱼ − Rᵢ)
```

Mᵢⱼ is a symmetric exchange rate in inverse days. The exchange terms conserve total population across the network. Spatial calibration estimates shared β and γ from multi-node observations.

## Technology and architecture

Python 3.12, PySide6, NumPy, SciPy, Matplotlib and pytest. The desktop application separates the scientific engine, data loading, estimation, optimisation and graphical interface.

| File | Responsibility |
|---|---|
| `main.py` | Application entry point and module navigation |
| `app.py` | SIR Control interface |
| `model.py`, `simulation.py` | SIR equations and numerical integration |
| `analysis.py`, `optimization.py` | Indicators and constrained intervention optimisation |
| `calibration_view.py`, `estimation.py`, `data_loader.py` | Historical data calibration and forecasting |
| `network_view.py`, `network_model.py` | Spatial epidemic simulation |
| `network_calibration_view.py`, `network_estimation.py`, `network_data_loader.py` | Spatial data loading, calibration and forecasting |
| `visualization.py`, `halloween_theme.py` | Scientific plots and Crimson visual theme |
| `assets/` | Logo and application icon |

## Kiro-assisted development

Kiro was used during the development of the project, including specification-driven planning and work on the SIR simulation and intervention optimisation. Subsequent development extended the application with calibration, spatial modelling and a customised desktop interface. The mathematical models and numerical results are documented to make the implementation understandable and reproducible.

## Known limitations

- **No cancellation**: once optimisation is started it runs to completion. The Run button is disabled while the optimiser is running.
- **Integer interval alignment**: optimisation intervals are aligned to whole days; non-integer durations are not supported.
- **Local solver**: SLSQP finds a local solution. Results are not guaranteed globally optimal; different initial guesses may yield different solutions.
- **Offline only**: no network calls, no web services, no Streamlit.
- **Model assumptions**: homogeneous mixing within each node, constant disease parameters and simplified symmetric mobility.
- **Validation**: synthetic-data experiments demonstrate numerical consistency, not real-world predictive accuracy. This is an educational scientific prototype, not a clinical or public-health decision system.

## Future work

Uncertainty quantification, validation against real-world datasets, richer mobility models and additional intervention constraints.
