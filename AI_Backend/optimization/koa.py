import time
import os
import json
import numpy as np
from optimization.fitness import Evaluator, normalize_interaction_weights

class KeplerOptimizationAlgorithm:
    """
    Kepler Optimization Algorithm (KOA) for Hybrid Recommender Hyperparameter Tuning.
    Search Space (6D continuous):
    x[0]: w_view in [0.1, 3.0]
    x[1]: w_cart in [1.0, 5.0]
    x[2]: w_purchase in [2.0, 10.0]
    x[3]: alpha_raw in [0.01, 1.0]
    x[4]: beta_raw in [0.01, 1.0]
    x[5]: gamma_raw in [0.01, 1.0]
    """
    def __init__(self, num_planets=15, max_iter=20, random_state=None):
        self.num_planets = num_planets
        self.max_iter = max_iter
        self.random_state = random_state
        self.rng = np.random.default_rng(random_state)
        self.lb = np.array([0.1, 1.0, 2.0, 0.01, 0.01, 0.01])
        self.ub = np.array([3.0, 5.0, 10.0, 1.0, 1.0, 1.0])
        self.dim = len(self.lb)
        self.evaluator = Evaluator()

    def optimize(self, save_to_file=True):
        start_time = time.time()

        # Initialize planets randomly in search space
        planets = np.zeros((self.num_planets, self.dim))
        fitness_values = np.zeros(self.num_planets)
        planet_metrics = []

        for i in range(self.num_planets):
            planets[i] = self.lb + self.rng.random(self.dim) * (self.ub - self.lb)
            fit, metrics = self.evaluator.evaluate_parameters(planets[i])
            fitness_values[i] = fit
            planet_metrics.append(metrics)

        # Sun is the best solution found so far
        best_idx = int(np.argmax(fitness_values))
        sun_position = planets[best_idx].copy()
        sun_fitness = float(fitness_values[best_idx])
        best_metrics = planet_metrics[best_idx]

        history = []

        for t in range(1, self.max_iter + 1):
            T_ratio = t / self.max_iter
            e = 0.2  # Orbit eccentricity

            for i in range(self.num_planets):
                R = np.linalg.norm(planets[i] - sun_position) + 1e-6
                V = self.rng.standard_normal(self.dim) * (1.0 - T_ratio) * (1.0 / np.sqrt(R))

                # Update orbital position using Kepler's Elliptical Motion
                if self.rng.random() < 0.5:
                    f_val = 2.0 * np.pi * self.rng.random()
                    planets[i] = planets[i] + V * np.sin(f_val) + (sun_position - planets[i]) * e
                else:
                    planets[i] = sun_position + V * (sun_position - planets[i])

                # Boundary clipping
                planets[i] = np.clip(planets[i], self.lb, self.ub)

                fit, metrics = self.evaluator.evaluate_parameters(planets[i])
                fitness_values[i] = fit

                if fit > sun_fitness:
                    sun_fitness = float(fit)
                    sun_position = planets[i].copy()
                    best_metrics = metrics

            # Normalize best alpha, beta, gamma for history log
            s_sum = sun_position[3] + sun_position[4] + sun_position[5]
            if s_sum <= 1e-6:
                norm_a, norm_b, norm_g = 0.3333, 0.3333, 0.3334
            else:
                norm_a = float(sun_position[3] / s_sum)
                norm_b = float(sun_position[4] / s_sum)
                norm_g = float(sun_position[5] / s_sum)

            nw_view, nw_cart, nw_purchase = normalize_interaction_weights(
                sun_position[0], sun_position[1], sun_position[2]
            )
            history.append({
                "iteration": t,
                "best_fitness": float(round(sun_fitness, 4)),
                "w_view": float(round(nw_view, 4)),
                "w_cart": float(round(nw_cart, 4)),
                "w_purchase": float(round(nw_purchase, 4)),
                "alpha": float(round(norm_a, 4)),
                "beta": float(round(norm_b, 4)),
                "gamma": float(round(norm_g, 4)),
                "precision": float(round(best_metrics.get("precision", 0), 4)),
                "ndcg": float(round(best_metrics.get("ndcg", 0), 4)),
                "map": float(round(best_metrics.get("map", 0), 4))
            })

        execution_time = float(round(time.time() - start_time, 2))

        # Final parameter dictionary
        s_sum_final = sun_position[3] + sun_position[4] + sun_position[5]
        nw_view, nw_cart, nw_purchase = normalize_interaction_weights(
            sun_position[0], sun_position[1], sun_position[2]
        )
        best_parameters = {
            "w_view": float(round(nw_view, 4)),
            "w_cart": float(round(nw_cart, 4)),
            "w_purchase": float(round(nw_purchase, 4)),
            "alpha": float(round(sun_position[3] / s_sum_final, 4)),
            "beta": float(round(sun_position[4] / s_sum_final, 4)),
            "gamma": float(round(sun_position[5] / s_sum_final, 4))
        }

        result = {
            "algorithm": "Kepler Optimization Algorithm (KOA)",
            "num_planets": self.num_planets,
            "max_iterations": self.max_iter,
            "runtime_seconds": execution_time,
            "best_fitness": float(round(sun_fitness, 4)),
            "best_parameters": best_parameters,
            "metrics": best_metrics,
            "history": history
        }

        if save_to_file:
            config_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config"))
            os.makedirs(config_dir, exist_ok=True)
            params_file = os.path.join(config_dir, "best_params.json")
            with open(params_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

        return result

