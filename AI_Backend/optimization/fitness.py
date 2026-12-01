"""
Evaluator cho Hybrid Recommender (CF + Content-Based + Popularity).

Protocol (theo ke hoach 5 tuan):
    - Chia du lieu theo thoi gian cho TUNG user:
        + TEST  = n_test san pham co lan tuong tac CUOI CUNG
        + VALID = n_val san pham ngay truoc do
        + TRAIN = phan con lai
    - Optimizer (KOA/COA/hybrid) CHI duoc danh gia tren VALIDATION.
    - TEST chi dung mot lan o buoc bao cao cuoi, sau khi da chon tham so.
    - Candidate set luon loai bo san pham user da tuong tac trong tap fit.
      Khi danh gia validation, loai them cac san pham test de tranh ro ri.

Vector tham so:
    x = [w_view, w_cart, w_purchase, alpha_raw, beta_raw, gamma_raw]

Trong so View/Cart/Purchase duoc chuan hoa ve tong 9.0 (giu nguyen bo mac dinh
1/3/5). Ly do: cosine similarity chi phu thuoc TY LE giua cac trong so, nen
nhan ca 3 trong so voi cung mot so khong lam doi ket qua.
"""

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from database import engine
from data_loader import (
    load_user_interactions,
    build_matrix_from_dataframe,
    apply_event_cap,
)
from optimization.metrics import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    average_precision_at_k,
    hit_rate_at_k,
    aggregate_metrics,
)

WEIGHT_SUM = 9.0
K_DEFAULT = 5


def normalize_interaction_weights(w_view, w_cart, w_purchase, total=WEIGHT_SUM):
    """Chuan hoa 3 trong so ve tong `total`, giu nguyen ty le."""
    total = float(total)
    s = float(w_view) + float(w_cart) + float(w_purchase)
    if s <= 1e-9:
        third = total / 3.0
        return third, third, third
    return (
        total * float(w_view) / s,
        total * float(w_cart) / s,
        total * float(w_purchase) / s,
    )


class Evaluator:
    def __init__(self, n_val=10, n_test=10, k=K_DEFAULT, random_state=42):
        self.n_val = int(n_val)
        self.n_test = int(n_test)
        self.k = int(k)
        self.random_state = random_state
        self.engine = engine

        # Du lieu
        self.df = None
        self.train_df = None
        self.val_df = None
        self.fit_df_test = None

        self.val_user_actuals = {}
        self.test_user_actuals = {}

        self.df_products = None
        self.all_product_ids = []
        self.product_cat_map = {}

        # Cache theo tung split
        self.user_seen_train = {}
        self.user_seen_test = {}
        self.user_cat_weights_train = {}
        self.user_cat_weights_test = {}

        self.eval_users_val = []
        self.eval_users_test = []

        # Top-N cua lan danh gia gan nhat, dung cho kiem tra sanity
        self.last_topn = {}

        self.prepare_data()

    # ------------------------------------------------------------------
    # CHUAN BI DU LIEU
    # ------------------------------------------------------------------
    def prepare_data(self):
        # 1. San pham dang ban
        query_prod = """
            SELECT p.ProductId, p.Name, p.Price, p.Stock, p.CategoryId, c.Name AS CategoryName
            FROM Products p
            LEFT JOIN Categories c ON p.CategoryId = c.CategoryId
            WHERE p.IsActive = 1
        """
        self.df_products = pd.read_sql(query_prod, con=self.engine)
        self.all_product_ids = sorted(int(x) for x in self.df_products['ProductId'].tolist())
        self.product_cat_map = {
            int(row['ProductId']): (int(row['CategoryId']) if pd.notnull(row['CategoryId']) else 0)
            for _, row in self.df_products.iterrows()
        }

        # 2. Tach train / validation / test theo thoi gian cho tung user
        self.df = load_user_interactions()
        if self.df.empty:
            return
        self.df = self.df.sort_values(['UserId', 'CreatedAt'], kind='mergesort').reset_index(drop=True)

        train_parts, val_parts = [], []

        for uid, group in self.df.groupby('UserId'):
            uid = int(uid)
            # San pham sap xep theo lan tuong tac cuoi cung
            # P1: tie-break theo ProductId de ket qua chia on dinh giua cac
            # phien ban pandas/moi truong, khong phu thuoc thu tu quicksort.
            last_products = (
                group.drop_duplicates('ProductId', keep='last')
                     .sort_values(['CreatedAt', 'ProductId'], kind='mergesort')
            )
            test_pids = set(int(x) for x in last_products['ProductId'].tail(self.n_test))
            remaining = last_products[~last_products['ProductId'].isin(test_pids)]
            val_pids = set(int(x) for x in remaining['ProductId'].tail(self.n_val))

            if not val_pids or not test_pids:
                continue

            self.test_user_actuals[uid] = test_pids
            self.val_user_actuals[uid] = val_pids

            eval_pids = test_pids | val_pids
            train_parts.append(group[~group['ProductId'].isin(eval_pids)])
            val_parts.append(group[group['ProductId'].isin(val_pids)])

        if not train_parts:
            return

        # P2: ap event cap MOT LAN cho train/val truoc khi build cache,
        # novelty va ma tran. Split van dua tren du lieu raw de giu nguyen
        # quy tac chia theo san pham; cap chi gioi han so su kien moi cap
        # (UserId, ProductId, InteractionType).
        self.train_df = apply_event_cap(pd.concat(train_parts, ignore_index=True))
        self.val_df = apply_event_cap(pd.concat(val_parts, ignore_index=True))
        self.fit_df_test = pd.concat([self.train_df, self.val_df], ignore_index=True)

        # 3. Cache: san pham da thay + so thich category
        self._build_user_cache(
            self.train_df,
            self.user_seen_train,
            self.user_cat_weights_train,
        )
        self._build_user_cache(
            self.fit_df_test,
            self.user_seen_test,
            self.user_cat_weights_test,
        )

        self.eval_users_val = [
            uid for uid in self.val_user_actuals
            if uid in self.user_seen_train and self.val_user_actuals[uid]
        ]
        self.eval_users_test = [
            uid for uid in self.test_user_actuals
            if uid in self.user_seen_test and self.test_user_actuals[uid]
        ]

    def _build_user_cache(self, fit_df, seen_map, cat_weight_map):
        if fit_df is None or fit_df.empty:
            return

        seen_map.clear()
        cat_weight_map.clear()

        fit = fit_df.copy()
        fit['CategoryId'] = fit['ProductId'].map(self.product_cat_map)

        for uid, group in fit.groupby('UserId'):
            uid = int(uid)
            seen_map[uid] = set(int(x) for x in group['ProductId'].unique())

            counts = group['CategoryId'].value_counts(normalize=True).to_dict()
            cat_weight_map[uid] = {int(k): float(v) for k, v in counts.items()}

    # ------------------------------------------------------------------
    # TINH DIEM
    # ------------------------------------------------------------------
    @staticmethod
    def _normalize_scores(score_dict):
        if not score_dict:
            return {}
        values = np.array(list(score_dict.values()), dtype=float)
        lo, hi = float(values.min()), float(values.max())
        if hi - lo < 1e-9:
            return {k: 0.0 for k in score_dict}
        return {k: float((v - lo) / (hi - lo)) for k, v in score_dict.items()}

    @staticmethod
    def _build_novelty_map(fit_df):
        """
        Do kho (novelty) cua tung san pham = -log2(ty le tuong tac).

        San pham cang pho bien thi novelty cang thap.
        San pham chua xuat hien trong tap fit duoc gan novelty cao nhat.
        """
        counts = fit_df.groupby('ProductId').size().to_dict()
        total = max(1.0, float(len(fit_df)))
        novelty = {}
        for pid, count in counts.items():
            p = max(float(count) / total, 1e-12)
            novelty[int(pid)] = float(-np.log2(p))
        default_novelty = float(-np.log2(1.0 / total))
        return novelty, default_novelty

    def _get_context(self, split):
        """Tra ve (fit_df, actuals, seen_map, cat_weights, eval_users, exclude_test)."""
        if split == 'test':
            return (
                self.fit_df_test,
                self.test_user_actuals,
                self.user_seen_test,
                self.user_cat_weights_test,
                self.eval_users_test,
                False,
            )

        # validation: voi MOI user, loai them san pham test CUA CHINH USER DO
        # khoi candidate de tranh ro ri (khong loai toan bo test cua moi nguoi).
        return (
            self.train_df,
            self.val_user_actuals,
            self.user_seen_train,
            self.user_cat_weights_train,
            self.eval_users_val,
            True,
        )

    # ------------------------------------------------------------------
    # DANH GIA MOT VECTOR THAM SO
    # ------------------------------------------------------------------
    def evaluate_parameters(self, x, split='validation'):
        default_metrics = {
            "precision": 0.0,
            "recall": 0.0,
            "ndcg": 0.0,
            "map": 0.0,
            "hit_rate": 0.0,
            "novelty": 0.0,
            "coverage": 0.0,
            "alpha": 0.3333,
            "beta": 0.3333,
            "gamma": 0.3334,
            "w_view": 1.0,
            "w_cart": 3.0,
            "w_purchase": 5.0,
            "n_users": 0,
        }

        if self.train_df is None or self.train_df.empty:
            return 0.0, default_metrics

        w_view, w_cart, w_purchase, a_raw, b_raw, g_raw = x
        w_view, w_cart, w_purchase = normalize_interaction_weights(
            w_view, w_cart, w_purchase
        )

        a_raw = max(0.001, float(a_raw))
        b_raw = max(0.001, float(b_raw))
        g_raw = max(0.001, float(g_raw))
        s_sum = a_raw + b_raw + g_raw
        alpha = float(a_raw / s_sum)
        beta = float(b_raw / s_sum)
        gamma = float(g_raw / s_sum)

        fit_df, actuals, seen_map, cat_weights, eval_users, exclude_test = self._get_context(split)
        if fit_df is None or fit_df.empty or not eval_users:
            default_metrics.update({"alpha": alpha, "beta": beta, "gamma": gamma})
            return 0.0, default_metrics

        novelty_map, default_novelty = self._build_novelty_map(fit_df)
        topn_by_user = {}

        # 1. Ma tran User x Product
        weights = {1: w_view, 2: w_cart, 3: w_purchase, 4: 1.0}
        matrix = build_matrix_from_dataframe(fit_df, weights=weights)
        if matrix.empty:
            default_metrics.update({"alpha": alpha, "beta": beta, "gamma": gamma})
            return 0.0, default_metrics

        sim = cosine_similarity(matrix.values)
        sim_df = pd.DataFrame(sim, index=matrix.index, columns=matrix.index)

        # 2. Popularity (da chuan hoa min-max tren toan bo san pham)
        pop = matrix.sum(axis=0)
        pop_values = pop.values.astype(float)
        if pop_values.max() - pop_values.min() > 1e-9:
            pop_norm = (pop_values - pop_values.min()) / (pop_values.max() - pop_values.min())
        else:
            pop_norm = np.zeros_like(pop_values)
        pop_map = {int(pid): float(v) for pid, v in zip(pop.index, pop_norm)}

        product_set = self.all_product_ids
        rows = []
        recommended_all = set()

        for uid in eval_users:
            if uid not in matrix.index:
                continue

            relevant = actuals.get(uid, set())
            if not relevant:
                continue

            seen = seen_map.get(uid, set())
            excluded = set(seen)
            if exclude_test:
                excluded |= self.test_user_actuals.get(uid, set())
            candidates = [p for p in product_set if p not in excluded]

            # Khong con ung vien nao
            if not candidates:
                continue

            # --- CF scores ---
            cf_raw = {}
            if uid in sim_df.index:
                sim_scores = sim_df.loc[uid].drop(uid)
                top_k_users = sim_scores.nlargest(5)
                if top_k_users.sum() > 0:
                    vectors = matrix.loc[top_k_users.index, candidates].values
                    preds = np.dot(top_k_users.values, vectors) / top_k_users.sum()
                    for idx, pid in enumerate(candidates):
                        cf_raw[int(pid)] = float(preds[idx])
                else:
                    cf_raw = {int(p): 0.0 for p in candidates}
            else:
                cf_raw = {int(p): 0.0 for p in candidates}

            # --- Content-based scores ---
            cw = cat_weights.get(uid, {})
            cb_raw = {
                int(pid): float(cw.get(self.product_cat_map.get(int(pid), 0), 0.0))
                for pid in candidates
            }

            # --- Popularity scores ---
            pop_raw = {int(pid): pop_map.get(int(pid), 0.0) for pid in candidates}

            cf_n = self._normalize_scores(cf_raw)
            cb_n = self._normalize_scores(cb_raw)
            pop_n = self._normalize_scores(pop_raw)

            scores = {
                int(pid): (
                    alpha * cf_n.get(int(pid), 0.0)
                    + beta * cb_n.get(int(pid), 0.0)
                    + gamma * pop_n.get(int(pid), 0.0)
                )
                for pid in candidates
            }

            top_k = [
                pid for pid, _ in sorted(scores.items(), key=lambda item: item[1], reverse=True)[: self.k]
            ]
            topn_by_user[uid] = top_k

            rows.append({
                "precision": precision_at_k(top_k, relevant, self.k),
                "recall": recall_at_k(top_k, relevant, self.k),
                "ndcg": ndcg_at_k(top_k, relevant, self.k),
                "map": average_precision_at_k(top_k, relevant, self.k),
                "hit_rate": hit_rate_at_k(top_k, relevant, self.k),
                "novelty": float(np.mean([
                    novelty_map.get(int(pid), default_novelty) for pid in top_k
                ])) if top_k else 0.0,
            })
            recommended_all.update(top_k)

        metrics = aggregate_metrics(rows)
        self.last_topn = topn_by_user
        metrics["coverage"] = (
            len(recommended_all) / float(len(product_set)) if product_set else 0.0
        )
        metrics["alpha"] = alpha
        metrics["beta"] = beta
        metrics["gamma"] = gamma
        metrics["w_view"] = round(w_view, 4)
        metrics["w_cart"] = round(w_cart, 4)
        metrics["w_purchase"] = round(w_purchase, 4)
        metrics["n_users"] = len(rows)

        # 3. Fitness tong hop (chi dung metric ranking, khong dung RMSE)
        fitness = (
            0.4 * metrics["ndcg"]
            + 0.3 * metrics["map"]
            + 0.2 * metrics["precision"]
            + 0.1 * metrics["recall"]
        )

        metrics = {key: round(float(value), 4) for key, value in metrics.items()}
        return float(fitness), metrics

    # ------------------------------------------------------------------
    # BASELINE RANDOM (chay nhieu seed, bao cao mean + std)
    # ------------------------------------------------------------------
    def evaluate_random(self, split='validation', n_runs=10, seed=42):
        """
        Baseline Random: chon ngau nhien K san pham tu candidate set.

        Dung dung candidate set cua evaluator: loai san pham da tuong tac,
        va khi danh gia validation thi loai them san pham test cua chinh user.
        Chay nhieu lan de bao cao mean + std thay vi mot lan may man.
        """
        default_metrics = {
            "precision": 0.0, "recall": 0.0, "ndcg": 0.0, "map": 0.0,
            "hit_rate": 0.0, "novelty": 0.0, "coverage": 0.0,
            "precision_std": 0.0, "recall_std": 0.0, "ndcg_std": 0.0,
            "map_std": 0.0, "hit_rate_std": 0.0, "novelty_std": 0.0,
            "n_users": 0, "n_runs": 0,
        }

        fit_df, actuals, seen_map, _, eval_users, exclude_test = self._get_context(split)
        if fit_df is None or fit_df.empty or not eval_users:
            return 0.0, default_metrics

        novelty_map, default_novelty = self._build_novelty_map(fit_df)
        product_set = self.all_product_ids
        run_metrics = []
        last_topn = {}

        for run in range(int(n_runs)):
            rng = np.random.default_rng(int(seed) + run)
            rows = []
            recommended_all = set()
            topn_by_user = {}

            for uid in eval_users:
                relevant = actuals.get(uid, set())
                if not relevant:
                    continue

                excluded = set(seen_map.get(uid, set()))
                if exclude_test:
                    excluded |= self.test_user_actuals.get(uid, set())
                candidates = [p for p in product_set if p not in excluded]
                if not candidates:
                    continue

                k = min(self.k, len(candidates))
                top_k = [int(p) for p in rng.choice(candidates, size=k, replace=False)]
                topn_by_user[uid] = top_k
                recommended_all.update(top_k)

                rows.append({
                    "precision": precision_at_k(top_k, relevant, self.k),
                    "recall": recall_at_k(top_k, relevant, self.k),
                    "ndcg": ndcg_at_k(top_k, relevant, self.k),
                    "map": average_precision_at_k(top_k, relevant, self.k),
                    "hit_rate": hit_rate_at_k(top_k, relevant, self.k),
                    "novelty": float(np.mean([
                        novelty_map.get(int(pid), default_novelty) for pid in top_k
                    ])) if top_k else 0.0,
                })

            if not rows:
                continue

            metrics = aggregate_metrics(rows)
            metrics["coverage"] = (
                len(recommended_all) / float(len(product_set)) if product_set else 0.0
            )
            metrics["n_users"] = len(rows)
            run_metrics.append(metrics)
            last_topn = topn_by_user

        if not run_metrics:
            return 0.0, default_metrics

        metric_keys = [
            "precision", "recall", "ndcg", "map",
            "hit_rate", "novelty", "coverage", "n_users",
        ]
        mean_metrics = {
            key: float(np.mean([m[key] for m in run_metrics])) for key in metric_keys
        }
        for key in ("precision", "recall", "ndcg", "map", "hit_rate", "novelty"):
            mean_metrics[f"{key}_std"] = float(np.std([m[key] for m in run_metrics]))
        mean_metrics["n_runs"] = len(run_metrics)

        fitness = (
            0.4 * mean_metrics["ndcg"]
            + 0.3 * mean_metrics["map"]
            + 0.2 * mean_metrics["precision"]
            + 0.1 * mean_metrics["recall"]
        )

        self.last_topn = last_topn
        rounded = {key: round(float(value), 4) for key, value in mean_metrics.items()}
        rounded["n_runs"] = int(mean_metrics["n_runs"])
        return float(fitness), rounded

    # ------------------------------------------------------------------
    # DANH GIA TEST (chi goi MOT LAN sau khi da chon tham so)
    # ------------------------------------------------------------------
    def evaluate_test(self, x):
        return self.evaluate_parameters(x, split='test')
