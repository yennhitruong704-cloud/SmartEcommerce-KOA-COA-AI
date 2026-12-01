import sys
import os
import pandas as pd
import numpy as np
from sqlalchemy import text

# Ensure root AI_Backend directory is in sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import engine
from user_profiling.user_profile import user_profile_analyzer

class ContentBasedRecommender:
    """
    Content-Based Recommendation Engine for SmartShop AI.
    Calculates product relevance scores based on user category preferences and price affinity.
    """
    def __init__(self, db_engine=None, w_category=0.7, w_price=0.3):
        self.engine = db_engine or engine
        self.w_category = w_category
        self.w_price = w_price

    def predict_top_n(self, user_id: int, top_n: int = 5) -> list:
        """
        Generate Content-Based product recommendations for a target user_id.
        """
        # 1. Fetch User Profile
        profile_res = user_profile_analyzer.get_user_profile(user_id)
        if profile_res.get("status") == "error":
            return []

        user_metrics = profile_res.get("metrics", {})
        top_categories = profile_res.get("topCategories", [])
        price_pref = profile_res.get("pricePreference", {})
        frequently_interacted = profile_res.get("frequentlyInteractedProducts", [])

        # Build category interest weight dictionary {categoryId: weight}
        category_weights = {}
        for cat in top_categories:
            cat_id = cat["categoryId"]
            pct = cat["percentage"] / 100.0  # Normalize percentage to [0, 1]
            category_weights[cat_id] = pct

        avg_price = price_pref.get("avgPriceInteracted", 0.0)

        # Set of products already purchased/interacted heavily by user to avoid recommending identical items
        interacted_product_ids = {p["productId"] for p in frequently_interacted}

        # 2. Fetch all active Products with Category info from SQL Server
        products_query = """
            SELECT p.ProductId, p.Name, p.Price, p.Stock, p.CategoryId, c.Name AS CategoryName
            FROM Products p
            LEFT JOIN Categories c ON p.CategoryId = c.CategoryId
            WHERE p.IsActive = 1
        """
        df_products = pd.read_sql(products_query, con=self.engine)

        if df_products.empty:
            return []

        # 3. Calculate ContentScore for each candidate product
        candidate_scores = []

        for _, prod in df_products.iterrows():
            pid = int(prod['ProductId'])
            cid = int(prod['CategoryId']) if pd.notnull(prod['CategoryId']) else 0
            price = float(prod['Price'])

            # Skip products the user has interacted heavily with or purchased
            if pid in interacted_product_ids:
                continue

            # A. Category Match Score (0.0 to 1.0)
            cat_score = category_weights.get(cid, 0.0)

            # B. Price Affinity Score (0.0 to 1.0)
            if avg_price > 0:
                price_diff_ratio = abs(price - avg_price) / max(1.0, avg_price)
                price_score = max(0.0, 1.0 - price_diff_ratio)
            else:
                price_score = 0.5  # Neutral score if user has no price history

            # C. Weighted Combined ContentScore
            content_score = (self.w_category * cat_score) + (self.w_price * price_score)

            candidate_scores.append({
                "productId": pid,
                "productName": prod['Name'],
                "categoryName": prod['CategoryName'] or "N/A",
                "price": price,
                "contentScore": float(round(content_score, 4)),
                "categoryMatchScore": float(round(cat_score, 4)),
                "priceMatchScore": float(round(price_score, 4))
            })

        # 4. Sort products by contentScore descending
        candidate_scores.sort(key=lambda x: x["contentScore"], reverse=True)

        # Return Top N candidates
        return candidate_scores[:top_n]


# Singleton instance
content_based_recommender = ContentBasedRecommender()

if __name__ == "__main__":
    print("==========================================================")
    print("  TEST CONTENT-BASED RECOMMENDATION ENGINE")
    print("==========================================================")
    
    test_user_id = 4  # Customer 1
    print(f"Generating Content-Based Recommendations for UserId = {test_user_id}...")
    recs = content_based_recommender.predict_top_n(user_id=test_user_id, top_n=5)
    
    import json
    print(json.dumps(recs, indent=2, ensure_ascii=False))
