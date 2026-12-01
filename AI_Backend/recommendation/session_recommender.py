import sys
import os
import pandas as pd
from database import engine

class SessionRecommender:
    """
    Phase 8: Real-Time Session-Based Recommender.
    Provides immediate personalized recommendations for anonymous guests and new users 
    based on recently viewed products in current session (SessionProducts).
    """
    def __init__(self, db_engine=None):
        self.engine = db_engine or engine

    def predict_session_recommendations(self, session_product_ids: list, top_n: int = 5) -> list:
        if not session_product_ids:
            return []

        # 1. Fetch categories of session products
        pids_str = ",".join(str(int(pid)) for pid in session_product_ids if str(pid).isdigit())
        if not pids_str:
            return []

        query_cats = f"""
            SELECT CategoryId, Price FROM Products WHERE ProductId IN ({pids_str})
        """
        df_session_meta = pd.read_sql(query_cats, con=self.engine)
        if df_session_meta.empty:
            return []

        target_cat_ids = df_session_meta['CategoryId'].unique().tolist()
        avg_session_price = df_session_meta['Price'].mean()

        # 2. Fetch candidate active products in same categories
        cats_str = ",".join(str(cid) for cid in target_cat_ids if cid > 0)
        if not cats_str:
            return []

        query_candidates = f"""
            SELECT p.ProductId, p.Name, p.Price, p.Stock, p.CategoryId, c.Name AS CategoryName
            FROM Products p
            LEFT JOIN Categories c ON p.CategoryId = c.CategoryId
            WHERE p.IsActive = 1 AND p.CategoryId IN ({cats_str}) AND p.ProductId NOT IN ({pids_str})
        """
        df_candidates = pd.read_sql(query_candidates, con=self.engine)
        if df_candidates.empty:
            return []

        results = []
        for _, row in df_candidates.iterrows():
            pid = int(row['ProductId'])
            price = float(row['Price'])
            price_diff = abs(price - avg_session_price) / max(1.0, avg_session_price)
            price_score = max(0.0, 1.0 - price_diff)
            score = float(round(0.7 + 0.3 * price_score, 4))

            results.append({
                "productId": pid,
                "productName": row['Name'],
                "categoryName": row['CategoryName'] or "N/A",
                "price": price,
                "hybridScore": score,
                "cfScoreNorm": 0.0,
                "contentScoreNorm": float(round(price_score, 4)),
                "popularityScoreNorm": 0.5
            })

        results.sort(key=lambda x: x["hybridScore"], reverse=True)
        return results[:top_n]

    def recommend(self, session_interactions: list = None, user_id: int = None, top_n: int = 5) -> dict:
        session_product_ids = []
        if session_interactions:
            for item in session_interactions:
                if isinstance(item, dict) and "productId" in item:
                    session_product_ids.append(item["productId"])
                elif isinstance(item, (int, str)) and str(item).isdigit():
                    session_product_ids.append(int(item))

        if session_product_ids:
            recs = self.predict_session_recommendations(session_product_ids=session_product_ids, top_n=top_n)
            if recs:
                return {
                    "recommendationType": "Real-time Session-Based",
                    "recommendedProducts": recs
                }

        # Fallback to Hybrid or Popularity if session is empty or not enough session products
        from recommendation.hybrid_recommender import hybrid_recommender
        fallback_uid = user_id if user_id and user_id > 0 else 1
        res = hybrid_recommender.predict_top_n(user_id=fallback_uid, top_n=top_n)
        return {
            "recommendationType": "Popularity Fallback (Cold Start)",
            "recommendedProducts": res.get("recommendedProducts", [])
        }

session_recommender = SessionRecommender()
