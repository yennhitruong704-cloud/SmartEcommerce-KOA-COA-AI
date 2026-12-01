"""
Baseline evaluation cho Hybrid Recommender.

Protocol:
    - Cung mot cach chia train/validation/test voi Evaluator.
    - Cung candidate set: loai san pham da tuong tac (va test cua chinh user
      khi danh gia validation).
    - Cung K.
    - Baseline duoc danh gia tren validation va test. Test chi de bao cao,
      KHONG dung de chon tham so.

Baseline:
    - Random        : chon ngau nhien K san pham, chay nhieu seed.
    - MostPopular   : chi dung thanh phan Popularity (gamma = 1).
    - UserKNN-CF    : chi dung Collaborative Filtering user-user (alpha = 1).
    - Content-Based : chi dung Content-Based (beta = 1) - muc tham chieu.
    - Hybrid        : tham so tot nhat tu KOA -> COA - muc tham chieu.
"""

import json
import os

import numpy as np

from data_loader import build_matrix_from_dataframe
from optimization.fitness import Evaluator, normalize_interaction_weights

# x = [w_view, w_cart, w_purchase, alpha_raw, beta_raw, gamma_raw]
BASELINE_PARAMS = {
    "MostPopular": [1.0, 3.0, 5.0, 0.001, 0.001, 1.0],
    "UserKNN-CF": [1.0, 3.0, 5.0, 1.0, 0.001, 0.001],
    "Content-Based": [1.0, 3.0, 5.0, 0.001, 1.0, 0.001],
}

# Hybrid voi tham so mac dinh, truoc khi KOA/COA toi uu.
# Dung de tach phan dong gop cua toi uu tham so.
HYBRID_DEFAULT_X = [1.0, 3.0, 5.0, 0.50, 0.35, 0.15]


def load_optimized_x():
    """Doc tham so Hybrid da toi uu tu config/best_params.json."""
    config_file = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "config", "best_params.json")
    )
    defaults = {
        "w_view": 1.0,
        "w_cart": 3.0,
        "w_purchase": 5.0,
        "alpha": 0.50,
        "beta": 0.35,
        "gamma": 0.15,
    }

    if os.path.exists(config_file):
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            defaults.update(data.get("best_parameters", {}))
        except Exception as e:
            print(f"Warning loading optimized params: {e}")

    w_view, w_cart, w_purchase = normalize_interaction_weights(
        defaults["w_view"], defaults["w_cart"], defaults["w_purchase"]
    )
    x = [
        w_view,
        w_cart,
        w_purchase,
        defaults["alpha"],
        defaults["beta"],
        defaults["gamma"],
    ]
    return x, defaults


def check_topn(ev, split, n_users=5):
    """Kiem tra top-N cua lan danh gia gan nhat khong chua san pham da tuong tac."""
    seen_map = ev.user_seen_test if split == "test" else ev.user_seen_train
    eval_users = ev.eval_users_test if split == "test" else ev.eval_users_val

    details = []
    passed = True

    for uid in eval_users[:n_users]:
        excluded = set(seen_map.get(uid, set()))
        if split == "validation":
            excluded |= ev.test_user_actuals.get(uid, set())

        recs = [int(pid) for pid in ev.last_topn.get(uid, [])]
        overlap = sorted(set(recs) & excluded)
        if overlap:
            passed = False

        details.append({
            "userId": int(uid),
            "topN": recs,
            "nExcluded": len(excluded),
            "overlap": overlap,
        })

    return {"passed": passed, "users": details}


def _gini(values):
    """He so Gini cua phan bo tuong tac (0 = deu, 1 = doc hoan toan)."""
    x = np.sort(np.asarray(values, dtype=float))
    if x.size == 0 or x.sum() <= 0:
        return 0.0
    n = x.size
    cumulative = np.cumsum(x)
    return float((n + 1 - 2 * np.sum(cumulative) / cumulative[-1]) / n)


def item_popularity_rows(ev, split="validation"):
    """Bang tan suat tuong tac cua tung san pham trong tap fit."""
    fit_df = ev.train_df if split == "validation" else ev.fit_df_test
    counts = fit_df.groupby("ProductId").size().to_dict()
    total = max(1, len(fit_df))

    product_info = {
        int(row["ProductId"]): {
            "name": row["Name"],
            "category": row["CategoryName"] if row["CategoryName"] else "N/A",
        }
        for _, row in ev.df_products.iterrows()
    }

    ordered = sorted(
        ((int(pid), int(counts.get(int(pid), 0))) for pid in ev.all_product_ids),
        key=lambda item: (-item[1], item[0]),
    )

    rows = []
    cumulative = 0
    for rank, (pid, count) in enumerate(ordered, start=1):
        cumulative += count
        rows.append({
            "rank": rank,
            "ProductId": pid,
            "Name": product_info.get(pid, {}).get("name", ""),
            "CategoryName": product_info.get(pid, {}).get("category", "N/A"),
            "interactions": count,
            "share": round(count / total, 6),
            "cumulativeShare": round(cumulative / total, 6),
        })
    return rows


def long_tail_summary(rows):
    """Tom tat phan bo long-tail tu bang item_popularity_rows."""
    if not rows:
        return {}

    total = sum(r["interactions"] for r in rows)
    n = len(rows)
    if total <= 0:
        return {"items": n, "interactions": 0}

    top_n = max(1, int(round(0.10 * n)))
    bottom_n = max(1, int(round(0.50 * n)))
    top_share = sum(r["interactions"] for r in rows[:top_n]) / total
    bottom_share = sum(r["interactions"] for r in rows[-bottom_n:]) / total

    return {
        "items": n,
        "interactions": int(total),
        "top10pct_items": top_n,
        "top10pct_share": round(float(top_share), 4),
        "bottom50pct_items": bottom_n,
        "bottom50pct_share": round(float(bottom_share), 4),
        "zero_interaction_items": sum(1 for r in rows if r["interactions"] == 0),
        "gini": round(_gini([r["interactions"] for r in rows]), 4),
    }


def train_matrix_stats(ev):
    """Do dac/thua cua ma tran train."""
    matrix = build_matrix_from_dataframe(
        ev.train_df, weights={1: 1.0, 2: 3.0, 3: 5.0, 4: 1.0}
    )
    if matrix.empty:
        return {"shape": [0, 0], "nonzero": 0, "density": 0.0, "sparsity": 1.0}

    nonzero = int((matrix.values > 0).sum())
    cells = int(matrix.shape[0] * matrix.shape[1])
    density = nonzero / float(cells) if cells else 0.0
    return {
        "shape": [int(matrix.shape[0]), int(matrix.shape[1])],
        "nonzero": nonzero,
        "density": round(float(density), 4),
        "sparsity": round(float(1.0 - density), 4),
    }


def run_baselines(k=5, n_runs_random=10, seed=42):
    """Chay toan bo baseline va tra ve dict ket qua."""
    ev = Evaluator(k=k, random_state=seed)
    optimized_x, optimized_params = load_optimized_x()

    results = {
        "metadata": {
            "date": "2026-11-03",
            "protocol": (
                "Chia train/validation/test theo thoi gian cho tung user; "
                "chon tham so tren validation; test chi de bao cao."
            ),
            "k": int(k),
            "n_val": int(ev.n_val),
            "n_test": int(ev.n_test),
            "n_runs_random": int(n_runs_random),
            "seed": int(seed),
            "users_validation": len(ev.eval_users_val),
            "users_test": len(ev.eval_users_test),
            "items": len(ev.all_product_ids),
            "train_rows": len(ev.train_df),
            "validation_rows": len(ev.val_df),
            "fit_validation_rows": len(ev.fit_df_test),
            "optimized_params": optimized_params,
        },
        "validation": {},
        "test": {},
        "topn_checks": {},
        "train_matrix": train_matrix_stats(ev),
    }

    for split in ("validation", "test"):
        # 1. Random
        fitness, metrics = ev.evaluate_random(
            split=split, n_runs=n_runs_random, seed=seed
        )
        results[split]["Random"] = {
            "fitness": round(float(fitness), 4),
            "metrics": metrics,
        }
        results["topn_checks"][f"{split}/Random"] = check_topn(ev, split)

        # 2. Cac baseline thanh phan
        for name, x in BASELINE_PARAMS.items():
            fitness, metrics = ev.evaluate_parameters(x, split=split)
            results[split][name] = {
                "fitness": round(float(fitness), 4),
                "parameters": {
                    "alpha": metrics["alpha"],
                    "beta": metrics["beta"],
                    "gamma": metrics["gamma"],
                },
                "metrics": metrics,
            }
            results["topn_checks"][f"{split}/{name}"] = check_topn(ev, split)

        # 3. Hybrid voi tham so mac dinh (truoc toi uu)
        fitness, metrics = ev.evaluate_parameters(HYBRID_DEFAULT_X, split=split)
        results[split]["Hybrid (default)"] = {
            "fitness": round(float(fitness), 4),
            "parameters": {
                "alpha": metrics["alpha"],
                "beta": metrics["beta"],
                "gamma": metrics["gamma"],
            },
            "metrics": metrics,
        }
        results["topn_checks"][f"{split}/Hybrid (default)"] = check_topn(ev, split)

        # 4. Hybrid da toi uu (muc tham chieu)
        fitness, metrics = ev.evaluate_parameters(optimized_x, split=split)
        results[split]["Hybrid (KOA->COA)"] = {
            "fitness": round(float(fitness), 4),
            "parameters": {
                "alpha": metrics["alpha"],
                "beta": metrics["beta"],
                "gamma": metrics["gamma"],
            },
            "metrics": metrics,
        }
        results["topn_checks"][f"{split}/Hybrid (KOA->COA)"] = check_topn(ev, split)

    rows = item_popularity_rows(ev, split="validation")
    results["item_popularity"] = rows
    results["long_tail"] = long_tail_summary(rows)

    return results
