import sys
import os
import pandas as pd
from database import engine
from user_profiling.user_profile import user_profile_analyzer

class ExplainableRecommender:
    """
    Phase 7: Data-driven Explanation Generator for Recommended Products.
    Generates human-readable explanations based on SQL Server User Profile, Categories, Price, and Scores.
    """
    def __init__(self, db_engine=None):
        self.engine = db_engine or engine

    def generate_explanation(self, user_id: int, product_item: dict) -> dict:
        pid = product_item.get("productId")
        category_name = product_item.get("categoryName", "Sản phẩm")
        price = product_item.get("price", 0.0)
        cf_score = product_item.get("cfScoreNorm", 0.0)
        cb_score = product_item.get("contentScoreNorm", 0.0)
        pop_score = product_item.get("popularityScoreNorm", 0.0)

        # Fetch user profile preferences if user_id > 0
        profile_data = {}
        if user_id > 0:
            res = user_profile_analyzer.get_user_profile(user_id)
            if res.get("status") == "success":
                profile_data = res

        top_categories = profile_data.get("topCategories", [])
        user_cat_names = [c["categoryName"] for c in top_categories]

        details = []
        primary_factor = "Tổng hợp xu hướng & sở thích"

        # 1. Content-based / Profile match
        if category_name in user_cat_names:
            details.append(f"Khớp với danh mục '{category_name}' bạn thường xuyên tương tác.")
            primary_factor = "Sở thích danh mục"
        elif cb_score > 0.4:
            details.append(f"Phù hợp với thói quen tìm kiếm sản phẩm phân khúc giá {price:,.0f} VNĐ của bạn.")

        # 2. Collaborative Filtering match
        if cf_score > 0.3:
            details.append(f"Được quan tâm và mua sắm bởi nhiều người dùng có hành vi mua sắm tương đồng với bạn.")
            if primary_factor == "Tổng hợp xu hướng & sở thích":
                primary_factor = "Hành vi người dùng tương đồng"

        # 3. Popularity match
        if pop_score >= 0.7:
            details.append(f"Dẫn đầu xu hướng nổi bật và nằm trong Top bán chạy trên hệ thống.")
            if primary_factor == "Tổng hợp xu hướng & sở thích":
                primary_factor = "Sản phẩm nổi bật"

        if not details:
            details.append("Sản phẩm có tỉ lệ đánh giá tích cực cao và được gợi ý cho bạn.")

        summary_text = " ".join(details)

        return {
            "primaryFactor": primary_factor,
            "summary": summary_text,
            "details": details
        }

    def get_explainable_recommendations(self, user_id: int, top_n: int = 5) -> list:
        from recommendation.hybrid_recommender import hybrid_recommender
        res = hybrid_recommender.predict_top_n(user_id=user_id, top_n=top_n)
        products = res.get("recommendedProducts", [])
        for p in products:
            exp = self.generate_explanation(user_id=user_id, product_item=p)
            p["reason"] = exp.get("summary")
            p["explanation"] = exp
        return products

explainable_recommender = ExplainableRecommender()
