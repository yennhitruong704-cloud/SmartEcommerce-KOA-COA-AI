import sys
import os
import json
import time
from datetime import datetime, timezone
import pandas as pd
import numpy as np
from sqlalchemy import text
from sklearn.metrics.pairwise import cosine_similarity

# Ensure root AI_Backend directory is in sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import engine
from data_loader import (
    apply_event_cap,
    build_user_product_matrix,
    load_active_products,
    load_user_interactions
)
from optimization.fitness import normalize_interaction_weights

# He so thuong ton kho (Inventory Boost) cho san pham co Stock >= 20
INVENTORY_BOOST_THRESHOLD = 20
INVENTORY_BOOST_SCORE = 0.05


class HybridRecommender:
    """
    Fast In-Memory + Real-Time Incremental Hybrid Recommendation Engine (< 50ms)
    with:
      1. Real-Time Inventory Constraint (Stock > 0 & IsActive == 1 filter + +0.05 Inventory Boost for Stock >= 20)
      2. Immediate Recency Adaptation
      3. Explainable AI (XAI) Vietnamese reasons
    """
    def __init__(self, db_engine=None):
        self.engine = db_engine or engine
        self._weights_cache = None
        self._products_cache = None
        self._base_matrix_cache = None
        self._pop_scores_cache = None
        self._cache_initialized = False

    def reload_in_memory_cache(self):
        self._weights_cache = self._read_weights_from_disk()
        iw = self._weights_cache["interaction_weights_map"]

        # 1. Load active products (including Stock and IsActive) from SQL Server
        df_products = load_active_products(in_stock_only=False)
        self._products_cache = {
            int(row['ProductId']): {
                "productId": int(row['ProductId']),
                "productName": row['Name'],
                "categoryId": int(row['CategoryId']) if pd.notnull(row['CategoryId']) else 0,
                "categoryName": row['CategoryName'] or "công nghệ cùng loại",
                "price": float(row['Price']),
                "stock": int(row['Stock']) if pd.notnull(row['Stock']) else 0,
                "isActive": bool(row['IsActive']) if pd.notnull(row['IsActive']) else True
            }
            for _, row in df_products.iterrows()
        }

        # 2. Load base interaction matrix & popularity scores
        df_interactions = load_user_interactions()
        if not df_interactions.empty:
            self._base_matrix_cache = build_user_product_matrix(weights=iw)
            df_calc = df_interactions.copy()
            df_calc['Weight'] = df_calc['InteractionType'].map(iw).fillna(1.0)
            pop_grouped = df_calc.groupby('ProductId')['Weight'].sum().to_dict()
            self._pop_scores_cache = {int(k): float(v) for k, v in pop_grouped.items()}
        else:
            self._base_matrix_cache = pd.DataFrame()
            self._pop_scores_cache = {}

        for pid in self._products_cache:
            if pid not in self._pop_scores_cache:
                self._pop_scores_cache[pid] = 0.0

        self._cache_initialized = True
        return self._weights_cache

    def _refresh_live_stock_status(self):
        """
        Lightweight query (< 2ms) to sync latest Stock & IsActive from Products table
        so any out-of-stock item is immediately excluded before ranking Top-N.
        """
        if not self._products_cache:
            return
        query = text("SELECT ProductId, Stock, IsActive FROM Products")
        with self.engine.connect() as conn:
            rows = conn.execute(query).fetchall()
        for row in rows:
            pid = int(row.ProductId)
            if pid in self._products_cache:
                self._products_cache[pid]["stock"] = int(row.Stock) if row.Stock is not None else 0
                self._products_cache[pid]["isActive"] = bool(row.IsActive)

    def _read_weights_from_disk(self) -> dict:
        config_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config"))
        best_weights_file = os.path.join(config_dir, "best_weights.json")
        locked_file = os.path.join(config_dir, "best_params_locked.json")
        params_file = os.path.join(config_dir, "best_params.json")

        target_file = best_weights_file
        if not os.path.exists(target_file):
            target_file = locked_file if os.path.exists(locked_file) else params_file

        w_view, w_cart, w_purchase, w_rating = 0.7354, 3.8950, 4.3696, 1.0000
        alpha, beta, gamma = 0.2998, 0.6599, 0.0402
        updated_at = datetime.now(timezone.utc).astimezone().isoformat()
        algorithm = "KOA -> COA Hybrid Sequential Optimization"

        if os.path.exists(target_file):
            try:
                with open(target_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                updated_at = data.get("updated_at", data.get("locked_at", updated_at))
                algorithm = data.get("algorithm", algorithm)
                weights_obj = data.get("weights", {})
                best_p = data.get("best_parameters", {})

                w_view = float(weights_obj.get("W1", best_p.get("w_view", w_view)))
                w_cart = float(weights_obj.get("W2", best_p.get("w_cart", w_cart)))
                w_purchase = float(weights_obj.get("W3", best_p.get("w_purchase", w_purchase)))
                w_rating = float(weights_obj.get("W4", best_p.get("w_rating", w_rating)))

                alpha = float(best_p.get("alpha", alpha))
                beta = float(best_p.get("beta", beta))
                gamma = float(best_p.get("gamma", gamma))
            except Exception as e:
                print(f"Warning loading weights from {target_file}: {e}")

        w_view, w_cart, w_purchase = normalize_interaction_weights(w_view, w_cart, w_purchase)
        s = alpha + beta + gamma
        if s > 0:
            alpha, beta, gamma = alpha / s, beta / s, gamma / s

        return {
            "algorithm": algorithm,
            "updated_at": updated_at,
            "source_file": os.path.basename(target_file),
            "W1": float(round(w_view, 4)),
            "W2": float(round(w_cart, 4)),
            "W3": float(round(w_purchase, 4)),
            "W4": float(round(w_rating, 4)),
            "alpha": float(round(alpha, 4)),
            "beta": float(round(beta, 4)),
            "gamma": float(round(gamma, 4)),
            "interaction_weights_map": {
                1: float(w_view),
                2: float(w_cart),
                3: float(w_purchase),
                4: float(w_rating)
            }
        }

    def get_cached_weights(self) -> dict:
        if not self._cache_initialized or self._weights_cache is None:
            self.reload_in_memory_cache()
        return self._weights_cache

    def _normalize_scores(self, score_dict: dict) -> dict:
        if not score_dict:
            return {}
        values = list(score_dict.values())
        min_val = min(values)
        max_val = max(values)
        denom = max_val - min_val
        if denom <= 1e-6:
            return {k: (0.0 if max_val == 0.0 else 0.5) for k in score_dict}
        return {k: float((v - min_val) / denom) for k, v in score_dict.items()}

    def _fetch_latest_user_interactions(self, user_id: int) -> pd.DataFrame:
        query = text("""
            SELECT InteractionId, UserId, ProductId, InteractionType, InteractionScore, CreatedAt
            FROM UserInteractions
            WHERE UserId = :uid
            ORDER BY CreatedAt DESC, InteractionId DESC
        """)
        with self.engine.connect() as conn:
            df_user = pd.read_sql(query, con=conn, params={"uid": int(user_id)})
        return df_user

    def _build_explanation_reason(
        self,
        is_cold_start: bool,
        is_latest_category_match: bool,
        contrib_cf: float,
        contrib_cb: float,
        contrib_pop: float,
        cat_match_score: float,
        category_name: str
    ) -> tuple:
        clean_cat = category_name if category_name and category_name != "N/A" else "phụ kiện cùng loại"

        if is_cold_start:
            return ("ProductQuality", "Sản phẩm nổi bật được đánh giá cao")

        if is_latest_category_match:
            return ("ContentBased_ItemKNN", f"Gợi ý vì bạn vừa quan tâm {clean_cat}")

        if contrib_cb >= contrib_cf and contrib_cb >= contrib_pop and cat_match_score > 0:
            return ("ContentBased_ItemKNN", f"Gợi ý vì bạn vừa quan tâm {clean_cat}")
        elif contrib_cf >= contrib_cb and contrib_cf >= contrib_pop and contrib_cf > 0:
            return ("UserKNN_CF", "Nhiều khách hàng có gu giống bạn đã chọn")
        else:
            if cat_match_score > 0:
                return ("ContentBased_ItemKNN", f"Gợi ý vì bạn vừa quan tâm {clean_cat}")
            return ("ProductQuality", "Sản phẩm nổi bật được đánh giá cao")

    def predict_top_n(
        self,
        user_id: int,
        top_n: int = 5,
        alpha: float = None,
        beta: float = None,
        gamma: float = None,
        k_neighbors: int = 5,
        similarity_threshold: float = 0.1,
        interaction_weights: dict = None
    ) -> dict:
        start_t = time.perf_counter()

        if not self._cache_initialized:
            self.reload_in_memory_cache()
        else:
            # Dong bo nhanh Stock va IsActive moi nhat (< 2ms)
            self._refresh_live_stock_status()

        cached_w = self._weights_cache
        if alpha is None:
            alpha = cached_w["alpha"]
        if beta is None:
            beta = cached_w["beta"]
        if gamma is None:
            gamma = cached_w["gamma"]

        total_w = alpha + beta + gamma
        if total_w > 0 and abs(total_w - 1.0) > 1e-5:
            alpha, beta, gamma = alpha / total_w, beta / total_w, gamma / total_w

        iw = interaction_weights or cached_w["interaction_weights_map"]
        all_product_dict = self._products_cache or {}

        if not all_product_dict:
            return {
                "weights": {"alpha": alpha, "beta": beta, "gamma": gamma},
                "interactionWeights": {"W1": cached_w["W1"], "W2": cached_w["W2"], "W3": cached_w["W3"], "W4": cached_w["W4"]},
                "excludedSeenCount": 0,
                "excludedOutOfStockCount": 0,
                "executionTimeMs": 0.0,
                "recommendations": [],
                "recommendedProducts": []
            }

        # 1. Fetch target user's latest interactions (< 3ms)
        df_user = self._fetch_latest_user_interactions(user_id)
        seen_product_ids = set()
        user_weighted_scores = {}
        latest_category_id = None
        latest_product_price = 0.0

        if not df_user.empty:
            latest_pid = int(df_user.iloc[0]['ProductId'])
            if latest_pid in all_product_dict:
                latest_category_id = all_product_dict[latest_pid]["categoryId"]
                latest_product_price = all_product_dict[latest_pid]["price"]

            df_user_capped = apply_event_cap(df_user)
            itype = df_user_capped['InteractionType']
            score = df_user_capped['InteractionScore']
            base_w = itype.map(iw).fillna(1.0)
            w4 = float(iw.get(4, 1.0))
            df_user_capped['WeightedScore'] = np.where(itype == 4, w4 * score, base_w)

            user_grouped = df_user_capped.groupby('ProductId')['WeightedScore'].sum().to_dict()
            for pid, w_score in user_grouped.items():
                pid_int = int(pid)
                if w_score > 0:
                    seen_product_ids.add(pid_int)
                    user_weighted_scores[pid_int] = float(w_score)

        is_cold_start = len(user_weighted_scores) == 0

        # 2. Fast In-Memory User-KNN (Collaborative Filtering)
        cf_raw_scores = {pid: 0.0 for pid in all_product_dict}
        base_matrix = self._base_matrix_cache

        if not is_cold_start and base_matrix is not None and not base_matrix.empty:
            cols = base_matrix.columns
            user_vec = np.array([user_weighted_scores.get(int(c), 0.0) for c in cols], dtype=float).reshape(1, -1)

            if user_id in base_matrix.index:
                base_matrix.loc[user_id] = user_vec[0]
                other_matrix = base_matrix.drop(index=user_id)
            else:
                other_matrix = base_matrix

            if not other_matrix.empty and np.any(user_vec > 0):
                sims = cosine_similarity(user_vec, other_matrix.values)[0]
                sim_series = pd.Series(sims, index=other_matrix.index)
                filtered_sims = sim_series[sim_series >= similarity_threshold]

                if not filtered_sims.empty:
                    top_k = filtered_sims.nlargest(k_neighbors)
                    sim_sum = float(np.sum(top_k.values))
                    if sim_sum > 0:
                        top_k_matrix = other_matrix.loc[top_k.index]
                        pred_vec = np.dot(top_k.values, top_k_matrix.values) / sim_sum
                        for col_idx, pid in enumerate(cols):
                            pid_int = int(pid)
                            if pid_int not in seen_product_ids:
                                cf_raw_scores[pid_int] = float(pred_vec[col_idx])

        # 3. Fast In-Memory Item-KNN / Content-Based with Immediate Recency Priority
        cb_raw_scores = {pid: 0.0 for pid in all_product_dict}
        cat_match_scores = {pid: 0.0 for pid in all_product_dict}

        if not is_cold_start:
            cat_totals = {}
            weighted_price_sum = 0.0
            total_u_weight = 0.0

            for pid, w_score in user_weighted_scores.items():
                meta = all_product_dict.get(pid)
                if meta:
                    cid = meta["categoryId"]
                    cat_totals[cid] = cat_totals.get(cid, 0.0) + w_score
                    weighted_price_sum += meta["price"] * w_score
                    total_u_weight += w_score

            cat_weights = {cid: val / total_u_weight for cid, val in cat_totals.items()} if total_u_weight > 0 else {}
            avg_price = (weighted_price_sum / total_u_weight) if total_u_weight > 0 else 0.0

            if latest_category_id is not None:
                cat_weights[latest_category_id] = max(cat_weights.get(latest_category_id, 0.0), 1.0)
                if latest_product_price > 0:
                    avg_price = 0.6 * latest_product_price + 0.4 * avg_price

            for pid, meta in all_product_dict.items():
                if pid in seen_product_ids:
                    continue
                cat_score = cat_weights.get(meta["categoryId"], 0.0)
                cat_match_scores[pid] = cat_score
                if avg_price > 0:
                    price_diff_ratio = abs(meta["price"] - avg_price) / max(1.0, avg_price)
                    price_score = max(0.0, 1.0 - price_diff_ratio)
                else:
                    price_score = 0.5
                cb_raw_scores[pid] = (0.75 * cat_score) + (0.25 * price_score)

        # 4. INVENTORY CONSTRAINT FILTERING (Stock > 0 & IsActive == 1)
        pop_raw_scores = self._pop_scores_cache or {pid: 0.0 for pid in all_product_dict}

        out_of_stock_ids = {
            int(pid) for pid, meta in all_product_dict.items()
            if meta.get("stock", 0) <= 0 or not meta.get("isActive", True)
        }

        # Filter out both seen products AND out-of-stock / inactive products (Stock <= 0)
        candidate_ids = [
            int(pid) for pid, meta in all_product_dict.items()
            if int(pid) not in seen_product_ids
            and meta.get("stock", 0) > 0
            and meta.get("isActive", True)
        ]

        # If user has seen all in-stock items in the latest category, allow other in-stock items in that category
        latest_cat_unseen = [
            pid for pid in candidate_ids
            if latest_category_id is not None and all_product_dict[pid]["categoryId"] == latest_category_id
        ]
        if latest_category_id is not None and len(latest_cat_unseen) < 2 and not df_user.empty:
            latest_pid = int(df_user.iloc[0]['ProductId'])
            for pid, meta in all_product_dict.items():
                if (
                    meta["categoryId"] == latest_category_id
                    and pid != latest_pid
                    and pid not in candidate_ids
                    and meta.get("stock", 0) > 0
                    and meta.get("isActive", True)
                ):
                    candidate_ids.append(pid)
                    cat_match_scores[pid] = 1.0
                    cb_raw_scores[pid] = 0.95

        cf_norm = self._normalize_scores({pid: cf_raw_scores.get(pid, 0.0) for pid in candidate_ids})
        cb_norm = self._normalize_scores({pid: cb_raw_scores.get(pid, 0.0) for pid in candidate_ids})
        pop_norm = self._normalize_scores({pid: pop_raw_scores.get(pid, 0.0) for pid in candidate_ids})

        results = []
        for pid in candidate_ids:
            meta = all_product_dict[pid]
            stock_qty = int(meta.get("stock", 0))
            s_cf = cf_norm.get(pid, 0.0)
            s_cb = cb_norm.get(pid, 0.0)
            s_pop = pop_norm.get(pid, 0.0)

            contrib_cf = alpha * s_cf
            contrib_cb = beta * s_cb
            contrib_pop = gamma * s_pop

            is_latest_cat = (latest_category_id is not None and meta["categoryId"] == latest_category_id)
            recency_bonus = 0.35 if is_latest_cat else 0.0

            # INVENTORY BOOST: +0.05 reward for products with abundant stock (Stock >= 20)
            inventory_boost = INVENTORY_BOOST_SCORE if stock_qty >= INVENTORY_BOOST_THRESHOLD else 0.0

            hybrid_score = contrib_cf + contrib_cb + contrib_pop + recency_bonus + inventory_boost

            dominant_comp, reason_text = self._build_explanation_reason(
                is_cold_start=is_cold_start,
                is_latest_category_match=is_latest_cat,
                contrib_cf=contrib_cf,
                contrib_cb=contrib_cb,
                contrib_pop=contrib_pop,
                cat_match_score=cat_match_scores.get(pid, 0.0),
                category_name=meta["categoryName"]
            )

            results.append({
                "productId": pid,
                "categoryId": int(meta["categoryId"]),
                "reason": reason_text,
                "dominantComponent": dominant_comp,
                "productName": meta["productName"],
                "categoryName": meta["categoryName"],
                "price": meta["price"],
                "stock": stock_qty,
                "inventoryBoost": float(round(inventory_boost, 4)),
                "hybridScore": float(round(hybrid_score, 4)),
                "cfScoreNorm": float(round(s_cf, 4)),
                "contentScoreNorm": float(round(s_cb, 4)),
                "popularityScoreNorm": float(round(s_pop, 4))
            })

        # Multi-Strategy Diversity Re-ranking:
        # Slot 1: Same-category Content-Based alternative
        # Slot 2: Frequently Bought Together / Complementary ecosystem category
        # Slot 3: User-KNN Collaborative Filtering (cross-category)
        # Slot 4+: 2nd Complementary / Diverse high-scoring Hybrid item
        complementary_map = {
            1: [10, 4, 3],
            2: [6, 5, 8, 7],
            3: [4, 10, 5],
            4: [10, 1, 3],
            5: [6, 7, 8, 2],
            6: [5, 8, 7, 2],
            7: [8, 5, 6, 2],
            8: [2, 7, 6, 5],
            9: [2, 8, 1],
            10: [1, 4, 3],
        }

        results.sort(key=lambda x: x["hybridScore"], reverse=True)
        top_results = []
        picked_ids = set()
        picked_cats = set()

        latest_cat_name = None
        if latest_category_id is not None:
            for m in all_product_dict.values():
                if m["categoryId"] == latest_category_id:
                    latest_cat_name = m["categoryName"]
                    break
        clean_latest_cat = latest_cat_name or "sản phẩm này"
        comp_cats = complementary_map.get(latest_category_id, []) if latest_category_id is not None else []

        # Slot 1: Best same-category item
        if latest_category_id is not None and len(top_results) < top_n:
            same_cat_pool = [r for r in results if r["categoryId"] == latest_category_id]
            if same_cat_pool:
                pick = dict(same_cat_pool[0])
                pick["reason"] = f"Gợi ý vì bạn vừa quan tâm {clean_latest_cat}"
                pick["dominantComponent"] = "ContentBased_ItemKNN"
                top_results.append(pick)
                picked_ids.add(pick["productId"])
                picked_cats.add(pick["categoryId"])

        # Slot 2: Best complementary / bought-together item (different category)
        if comp_cats and len(top_results) < top_n:
            comp_pool = [
                r for r in results
                if r["productId"] not in picked_ids and r["categoryId"] in comp_cats
            ]
            comp_pool.sort(
                key=lambda x: (comp_cats.index(x["categoryId"]), -x["hybridScore"])
            )
            if comp_pool:
                pick = dict(comp_pool[0])
                pick["reason"] = f"Thường được mua kèm với {clean_latest_cat}"
                pick["dominantComponent"] = "CoPurchase_Complementary"
                top_results.append(pick)
                picked_ids.add(pick["productId"])
                picked_cats.add(pick["categoryId"])

        # Slot 3: Best User-KNN Collaborative Filtering pick from a new category
        if len(top_results) < top_n:
            cf_pool = [
                r for r in results
                if r["productId"] not in picked_ids and r["categoryId"] not in picked_cats
            ]
            cf_pool.sort(key=lambda x: (-x["cfScoreNorm"], -x["hybridScore"]))
            if cf_pool:
                pick = dict(cf_pool[0])
                pick["reason"] = "Nhiều khách hàng có gu giống bạn đã chọn"
                pick["dominantComponent"] = "UserKNN_CF"
                top_results.append(pick)
                picked_ids.add(pick["productId"])
                picked_cats.add(pick["categoryId"])

        # Slot 4+: 2nd complementary or diverse top hybrid item
        while len(top_results) < top_n:
            comp_remaining = [
                r for r in results
                if r["productId"] not in picked_ids
                and r["categoryId"] not in picked_cats
                and r["categoryId"] in comp_cats
            ]
            if comp_remaining:
                pick = dict(comp_remaining[0])
                pick["reason"] = f"Phụ kiện & thiết bị liên quan {clean_latest_cat}"
                pick["dominantComponent"] = "Ecosystem_CrossCategory"
                top_results.append(pick)
                picked_ids.add(pick["productId"])
                picked_cats.add(pick["categoryId"])
                continue

            diverse_remaining = [
                r for r in results
                if r["productId"] not in picked_ids and r["categoryId"] not in picked_cats
            ]
            if not diverse_remaining:
                diverse_remaining = [r for r in results if r["productId"] not in picked_ids]
            if not diverse_remaining:
                break

            pick = dict(diverse_remaining[0])
            top_results.append(pick)
            picked_ids.add(pick["productId"])
            picked_cats.add(pick["categoryId"])

        elapsed_ms = float(round((time.perf_counter() - start_t) * 1000.0, 2))

        return {
            "weights": {
                "alpha": float(round(alpha, 4)),
                "beta": float(round(beta, 4)),
                "gamma": float(round(gamma, 4))
            },
            "interactionWeights": {
                "W1": cached_w["W1"],
                "W2": cached_w["W2"],
                "W3": cached_w["W3"],
                "W4": cached_w["W4"],
                "w_view": cached_w["W1"],
                "w_cart": cached_w["W2"],
                "w_purchase": cached_w["W3"],
                "w_rating": cached_w["W4"],
                "updated_at": cached_w["updated_at"]
            },
            "excludedSeenCount": len(seen_product_ids),
            "excludedOutOfStockCount": len(out_of_stock_ids),
            "executionTimeMs": elapsed_ms,
            "recommendations": [
                {"productId": int(item["productId"]), "reason": item["reason"]}
                for item in top_results
            ],
            "recommendedProducts": top_results
        }


# Singleton instance
hybrid_recommender = HybridRecommender()
