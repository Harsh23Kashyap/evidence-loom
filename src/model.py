"""Small ridge-logistic models with an explicit convergence gate."""

import math
import numpy as np

LAMBDAS = (0.001, 0.01, 0.1, 1.0)
TOLERANCE = 1e-8


def sigmoid(z):
    z = np.asarray(z, dtype=np.float64)
    return np.exp(-np.logaddexp(0.0, -z))


def objective_gradient_hessian(beta, design, target, regularizer):
    z = design @ beta
    probability = sigmoid(z)
    loss = float(np.mean(np.logaddexp(0.0, z) - target * z))
    penalty = np.r_[0.0, np.full(len(beta) - 1, regularizer)]
    objective = loss + float(np.dot(penalty * beta, beta)) / 2
    gradient = design.T @ (probability - target) / len(target) + penalty * beta
    hessian = (design.T * (probability * (1 - probability))) @ design / len(target)
    hessian += np.diag(penalty)
    return objective, gradient, hessian


def fit(features, labels, regularizer):
    x = np.asarray(features, dtype=np.float64)
    y = np.asarray(labels, dtype=np.float64)
    if x.ndim != 2 or y.shape != (len(x),) or not np.isfinite(x).all():
        raise ValueError("Invalid fit arrays")
    if set(y.tolist()) != {0.0, 1.0} or regularizer not in LAMBDAS:
        raise ValueError("Both target classes and a declared regularizer are required")
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    constant = x.min(axis=0) == x.max(axis=0)
    mean[constant] = x[0, constant]
    scale[constant] = 1.0
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))
    beta = np.zeros(design.shape[1], dtype=np.float64)
    beta[0] = math.log(float(y.mean()) / (1 - float(y.mean())))
    for iteration in range(101):
        objective, gradient, hessian = objective_gradient_hessian(
            beta, design, y, regularizer
        )
        residual = float(np.max(np.abs(gradient)))
        if not np.isfinite(objective) or not np.isfinite(gradient).all():
            raise ArithmeticError("Nonfinite logistic fit")
        if residual <= TOLERANCE:
            return {
                "lambda": regularizer,
                "mean": mean.tolist(),
                "scale": scale.tolist(),
                "weights": beta.tolist(),
                "objective": objective,
                "gradient_inf": residual,
                "iterations": iteration,
                "n_fit_units": len(x),
            }
        if iteration == 100:
            break
        direction = np.linalg.solve(hessian, gradient)
        decrease = float(np.dot(gradient, direction))
        if decrease <= 0 or not np.isfinite(direction).all():
            raise ArithmeticError("Invalid Newton direction")
        step = 1.0
        for _ in range(60):
            proposal = beta - step * direction
            next_objective = objective_gradient_hessian(
                proposal, design, y, regularizer
            )[0]
            if next_objective <= objective - 1e-4 * step * decrease:
                beta = proposal
                break
            step /= 2
        else:
            raise ArithmeticError("Logistic line search did not converge")
    raise ArithmeticError(
        "Logistic stationarity threshold not reached in 100 iterations"
    )


def predict(model, features):
    x = np.asarray(features, dtype=np.float64)
    mean = np.asarray(model["mean"])
    scale = np.asarray(model["scale"])
    beta = np.asarray(model["weights"])
    if x.ndim != 2 or x.shape[1] != len(mean) or not np.isfinite(x).all():
        raise ValueError("Prediction schema mismatch")
    return sigmoid(beta[0] + ((x - mean) / scale) @ beta[1:])
