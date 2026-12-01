import time
from optimization.fitness import Evaluator
from optimization.koa import KeplerOptimizationAlgorithm
from optimization.coa import CoatiOptimizationAlgorithm
from optimization.hybrid_koa_coa import KeplerCoatiHybridOptimizer

def run_comparative_experiment(num_agents=10, iterations=15, random_state=42, save_to_file=False):
    evaluator = Evaluator()

    # 1. Baseline parameters: Default fixed weights [w_v=1.0, w_c=3.0, w_p=5.0], alpha=0.50, beta=0.35, gamma=0.15
    baseline_x = [1.0, 3.0, 5.0, 0.50, 0.35, 0.15]
    start_base = time.time()
    base_fit, base_metrics = evaluator.evaluate_parameters(baseline_x)
    base_runtime = float(round(time.time() - start_base, 3))

    # 2. Run KOA optimization standalone
    koa = KeplerOptimizationAlgorithm(num_planets=num_agents, max_iter=iterations, random_state=random_state)
    koa_result = koa.optimize(save_to_file=False)

    # 3. Run COA optimization standalone
    coa = CoatiOptimizationAlgorithm(num_coatis=num_agents, max_iter=iterations, random_state=random_state)
    coa_result = coa.optimize(save_to_file=False)

    # 4. Run KOA -> COA Hybrid Sequential Pipeline
    hybrid_opt = KeplerCoatiHybridOptimizer(
        num_planets=num_agents,
        num_coatis=num_agents,
        max_iter_koa=iterations,
        max_iter_coa=iterations,
        random_state=random_state
    )
    hybrid_result = hybrid_opt.optimize(save_to_file=save_to_file)

    # Build 4-Way Comparative Summary Table
    baseline_summary = {
        "parameters": {
            "w_view": 1.0,
            "w_cart": 3.0,
            "w_purchase": 5.0,
            "alpha": 0.50,
            "beta": 0.35,
            "gamma": 0.15
        },
        "fitness": float(round(base_fit, 4)),
        "metrics": base_metrics,
        "runtime_seconds": base_runtime
    }

    comparison = {
        "Baseline_Fixed": baseline_summary,
        "KOA_Standalone": {
            "parameters": koa_result["best_parameters"],
            "fitness": koa_result["best_fitness"],
            "metrics": koa_result["metrics"],
            "runtime_seconds": koa_result["runtime_seconds"]
        },
        "COA_Standalone": {
            "parameters": coa_result["best_parameters"],
            "fitness": coa_result["best_fitness"],
            "metrics": coa_result["metrics"],
            "runtime_seconds": coa_result["runtime_seconds"]
        },
        "KOA_COA_Hybrid_Sequential": {
            "parameters": hybrid_result["final_solution"]["best_parameters"],
            "fitness": hybrid_result["final_solution"]["best_fitness"],
            "metrics": hybrid_result["final_solution"]["metrics"],
            "runtime_seconds": hybrid_result["total_runtime_seconds"],
            "refinement_gain_percentage": hybrid_result["final_solution"].get("refinement_gain_percentage", 0.0)
        }
    }

    # Determine Overall Winner
    methods = [
        ("KOA -> COA Hybrid Sequential", hybrid_result["final_solution"]["best_fitness"], hybrid_result["final_solution"]["best_parameters"]),
        ("Coati Optimization Algorithm (COA)", coa_result["best_fitness"], coa_result["best_parameters"]),
        ("Kepler Optimization Algorithm (KOA)", koa_result["best_fitness"], koa_result["best_parameters"]),
        ("Baseline Fixed", base_fit, baseline_summary["parameters"])
    ]
    methods.sort(key=lambda item: item[1], reverse=True)

    winner = methods[0][0]
    best_overall = methods[0][2]
    winner_fit = methods[0][1]

    # Calculate Improvement Percentage over Baseline
    fitness_gain = float(round(((winner_fit - base_fit) / max(1e-6, base_fit)) * 100, 2))

    # 5. Final hold-out TEST evaluation.
    # Chi chay MOT lan sau khi da chon xong tham so bang validation.
    # Khong dung ket qua nay de chon mo hinh.
    best_x = [
        best_overall.get("w_view", 1.0),
        best_overall.get("w_cart", 3.0),
        best_overall.get("w_purchase", 5.0),
        best_overall.get("alpha", 0.50),
        best_overall.get("beta", 0.35),
        best_overall.get("gamma", 0.15),
    ]
    test_fitness, test_metrics = evaluator.evaluate_test(best_x)

    return {
        "winner": winner,
        "fitness_gain_percentage": fitness_gain,
        "best_parameters": best_overall,
        "comparison": comparison,
        "final_test": {
            "note": "Hold-out test: chi dung de bao cao, KHONG dung de chon tham so.",
            "fitness": float(round(test_fitness, 4)),
            "metrics": test_metrics,
        },
        "koa_details": koa_result,
        "coa_details": coa_result,
        "hybrid_pipeline_details": hybrid_result
    }


