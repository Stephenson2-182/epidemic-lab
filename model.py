
def sir_model(y, t, beta, gamma):
    S, I, R = y
    dSdt = -beta * S * I
    dIdt = beta * S * I - gamma * I
    dRdt = gamma * I
    return [dSdt, dIdt, dRdt]


def controlled_sir_model(y, t, beta, gamma, u):
    S, I, R = y

    if callable(u):
        intervention = u(t)
    else:
        intervention = u

    effective_beta = beta * (1 - intervention)

    dSdt = -effective_beta * S * I
    dIdt = effective_beta * S * I - gamma * I
    dRdt = gamma * I

    return [dSdt, dIdt, dRdt]
