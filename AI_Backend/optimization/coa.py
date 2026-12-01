import time
import random
import numpy as np
from optimization.fitness import Evaluator, normalize_interaction_weights

class CoatiOptimizationAlgorithm:
    """
    Coati Optimization Algorithm (COA) for Hyperparameter Tuning.
    Search Space (6D continuous):
    x[0]: w_view in [0.1, 3.0]
    x[1]: w_cart in [1.0, 5.0]
    x[2]: w_purchase in [2.0, 10.0]
    x[3]: alpha_raw in [0.01, 1.0]
    x[4]: beta_raw in [0.01, 1.0]
    x[5]: gamma_raw in [0.01, 1.0]
    """
    def __init__(self, num_coatis=15, max_iter=20, random_state=None):
        self.num_coatis = num_coatis
        self.max_iter = max_iter
        self.random_state = random_state
        self.rng = np.random.default_rng(random_state)
        self.lb = np.array([0.1, 1.0, 2.0, 0.01, 0.01, 0.01])
        self.ub = np.array([3.0, 5.0, 10.0, 1.0, 1.0, 1.0])
        self.dim = len(self.lb)
        self.evaluator = Evaluator()

    def optimize(self, save_to_file=False, seed_solution=None):
        start_time = time.time()

        coatis = np.zeros((self.num_coatis, self.dim))
        fitness_values = np.zeros(self.num_coatis)
        coati_metrics = []

        # Population Initialization (Warm start if seed_solution provided)
        for i in range(self.num_coatis):
            if seed_solution is not None and i == 0:
                coatis[i] = np.clip(np.array(seed_solution), self.lb, self.ub)
            elif seed_solution is not None and i < int(self.num_coatis * 0.6):
                # 60% of coatis explore in tight local neighborhood around seed
                noise = self.rng.normal(0, 0.08, self.dim) * (self.ub - self.lb)
                coatis[i] = np.clip(np.array(seed_solution) + noise, self.lb, self.ub)
            else:
                # Rest are uniform random across search space
                coatis[i] = self.lb + self.rng.random(self.dim) * (self.ub - self.lb)

            fit, metrics = self.evaluator.evaluate_parameters(coatis[i])
            fitness_values[i] = fit
            coati_metrics.append(metrics)

        best_idx = int(np.argmax(fitness_values))
        best_coati = coatis[best_idx].copy()
        best_fitness = float(fitness_values[best_idx])
        best_metrics = coati_metrics[best_idx]

        history = []

        for t in range(1, self.max_iter + 1):
            for i in range(self.num_coatis):
                # Phase 1: Exploration
                iguana_pos = best_coati.copy()
                I = round(1 + self.rng.random())
                if i < self.num_coatis // 2:
                    new_pos = coatis[i] + self.rng.random() * (iguana_pos - I * coatis[i])
                else:
                    rand_ground = self.lb + self.rng.random(self.dim) * (self.ub - self.lb)
                    new_pos = coatis[i] + self.rng.random() * (rand_ground - I * coatis[i])

                new_pos = np.clip(new_pos, self.lb, self.ub)
                fit1, m1 = self.evaluator.evaluate_parameters(new_pos)
                if fit1 > fitness_values[i]:
                    coatis[i] = new_pos
                    fitness_values[i] = fit1
                    if fit1 > best_fitness:
                        best_fitness = float(fit1)
                        best_coati = new_pos.copy()
                        best_metrics = m1

                # Phase 2: Exploitation
                r = 0.2 * (1.0 - t / self.max_iter)
                lb_local = np.maximum(self.lb, coatis[i] - r * (self.ub - self.lb))
                ub_local = np.minimum(self.ub, coatis[i] + r * (self.ub - self.lb))

                new_pos2 = coatis[i] + (2 * self.rng.random(self.dim) - 1) * (ub_local - lb_local)
                new_pos2 = np.clip(new_pos2, self.lb, self.ub)

                fit2, m2 = self.evaluator.evaluate_parameters(new_pos2)
                if fit2 > fitness_values[i]:
                    coatis[i] = new_pos2
                    fitness_values[i] = fit2
                    if fit2 > best_fitness:
                        best_fitness = float(fit2)
                        best_coati = new_pos2.copy()
                        best_metrics = m2

            s_sum = best_coati[3] + best_coati[4] + best_coati[5]
            norm_a = float(best_coati[3] / s_sum) if s_sum > 0 else 0.3333
            norm_b = float(best_coati[4] / s_sum) if s_sum > 0 else 0.3333
            norm_g = float(best_coati[5] / s_sum) if s_sum > 0 else 0.3334

            nw_view, nw_cart, nw_purchase = normalize_interaction_weights(
                best_coati[0], best_coati[1], best_coati[2]
            )
            history.append({
                "iteration": t,
                "best_fitness": float(round(best_fitness, 4)),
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
        s_sum_final = best_coati[3] + best_coati[4] + best_coati[5]
        nw_view, nw_cart, nw_purchase = normalize_interaction_weights(
            best_coati[0], best_coati[1], best_coati[2]
        )
        best_parameters = {
            "w_view": float(round(nw_view, 4)),
            "w_cart": float(round(nw_cart, 4)),
            "w_purchase": float(round(nw_purchase, 4)),
            "alpha": float(round(best_coati[3] / s_sum_final, 4)),
            "beta": float(round(best_coati[4] / s_sum_final, 4)),
            "gamma": float(round(best_coati[5] / s_sum_final, 4))
        }

        result = {
            "algorithm": "Coati Optimization Algorithm (COA)",
            "num_coatis": self.num_coatis,
            "max_iterations": self.max_iter,
            "runtime_seconds": execution_time,
            "best_fitness": float(round(best_fitness, 4)),
            "best_parameters": best_parameters,
            "metrics": best_metrics,
            "history": history
        }

        if save_to_file:
            import os, json
            config_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config"))
            os.makedirs(config_dir, exist_ok=True)
            params_file = os.path.join(config_dir, "best_params.json")
            with open(params_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

        return result


