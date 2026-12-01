import time

import numpy as np

from optimization.fitness import Evaluator, normalize_interaction_weights


class RandomSearchOptimizer:
    """
    Random Search baseline with the same 6D search space as KOA/COA.

    Budget is measured by the number of validation objective evaluations.
    This class is used only for the fair comparison; it does not write config.
    """

    # Must match the raw search bounds used by KOA/COA.
    LB = np.array([0.1, 1.0, 2.0, 0.01, 0.01, 0.01])
    UB = np.array([3.0, 5.0, 10.0, 1.0, 1.0, 1.0])

    def __init__(self, budget=200, random_state=None):
        self.budget = int(budget)
        self.random_state = random_state
        self.rng = np.random.default_rng(random_state)
        self.lb = self.LB.copy()
        self.ub = self.UB.copy()
        self.dim = len(self.lb)
        self.evaluator = Evaluator()

    def optimize(self):
        if self.budget <= 0:
            raise ValueError("budget must be positive")

        start_time = time.time()
        best_x = None
        best_fitness = -np.inf
        best_metrics = None
        history = []

        for i in range(self.budget):
            x = self.lb + self.rng.random(self.dim) * (self.ub - self.lb)
            fitness, metrics = self.evaluator.evaluate_parameters(x)

            if fitness > best_fitness:
                best_fitness = float(fitness)
                best_x = x.copy()
                best_metrics = metrics
                history.append({
                    "evaluation": i + 1,
                    "best_fitness": float(round(best_fitness, 4)),
                })

        w_view, w_cart, w_purchase = normalize_interaction_weights(
            best_x[0], best_x[1], best_x[2]
        )
        s_sum = float(best_x[3] + best_x[4] + best_x[5])
        if s_sum <= 1e-12:
            alpha, beta, gamma = 0.3333, 0.3333, 0.3334
        else:
            alpha = float(best_x[3] / s_sum)
            beta = float(best_x[4] / s_sum)
            gamma = float(best_x[5] / s_sum)

        best_parameters = {
            "w_view": float(round(w_view, 4)),
            "w_cart": float(round(w_cart, 4)),
            "w_purchase": float(round(w_purchase, 4)),
            "alpha": float(round(alpha, 4)),
            "beta": float(round(beta, 4)),
            "gamma": float(round(gamma, 4)),
        }

        return {
            "algorithm": "Random Search",
            "budget": self.budget,
            "evaluations": self.budget,
            "runtime_seconds": float(round(time.time() - start_time, 2)),
            "best_fitness": float(round(best_fitness, 4)),
            "best_parameters": best_parameters,
            "metrics": best_metrics,
            "history": history,
        }
