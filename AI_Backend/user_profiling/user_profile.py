import sys
import os
import pandas as pd
import numpy as np
from sqlalchemy import text

# Ensure root AI_Backend directory is in sys.path when running script directly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database import engine

class UserProfileAnalyzer:
    """
    User Profiling Module for SmartShop AI E-Commerce System.
    Analyzes user interactions, purchase history, ratings, category interests, and price preferences.
    """
    def __init__(self, db_engine=None):
        self.engine = db_engine or engine

    def get_user_profile(self, user_id: int) -> dict:
        """
        Build a comprehensive user preference profile for a given user_id using real SQL Server data.
        """
        # 1. Fetch User Basic Info
        user_query = text("""
            SELECT UserId, Username, FullName, Email, Role, Address, CreatedAt
            FROM Users
            WHERE UserId = :uid
        """)
        
        with self.engine.connect() as conn:
            user_res = conn.execute(user_query, {"uid": user_id}).mappings().first()

        if not user_res:
            return {
                "status": "error",
                "message": f"User with UserId {user_id} not found."
            }

        user_info = dict(user_res)

        # 2. Fetch User Interactions joined with Product & Category information
        interactions_query = """
            SELECT 
                ui.InteractionId,
                ui.UserId,
                ui.ProductId,
                ui.InteractionType,
                ui.InteractionScore,
                ui.CreatedAt,
                p.Name AS ProductName,
                p.Price AS ProductPrice,
                p.CategoryId,
                c.Name AS CategoryName
            FROM UserInteractions ui
            JOIN Products p ON ui.ProductId = p.ProductId
            LEFT JOIN Categories c ON p.CategoryId = c.CategoryId
            WHERE ui.UserId = %(user_id)s
        """.replace("%(user_id)s", str(int(user_id)))

        df_interactions = pd.read_sql(interactions_query, con=self.engine)

        # 3. Fetch Orders summary for average order value calculation
        orders_query = """
            SELECT OrderId, TotalAmount, Status, CreatedAt
            FROM Orders
            WHERE UserId = %(user_id)s
        """.replace("%(user_id)s", str(int(user_id)))

        df_orders = pd.read_sql(orders_query, con=self.engine)

        # 4. Fetch Ratings summary
        ratings_query = """
            SELECT RatingId, ProductId, RatingValue, Review, CreatedAt
            FROM Ratings
            WHERE UserId = %(user_id)s
        """.replace("%(user_id)s", str(int(user_id)))

        df_ratings = pd.read_sql(ratings_query, con=self.engine)

        # ---------------------------------------------------------------------
        # COMPUTE METRICS & PROFILE FEATURES
        # ---------------------------------------------------------------------
        
        # Summary counts
        total_interactions = len(df_interactions)
        total_views = int((df_interactions['InteractionType'] == 1).sum()) if not df_interactions.empty else 0
        total_cart_additions = int((df_interactions['InteractionType'] == 2).sum()) if not df_interactions.empty else 0
        total_purchases = int((df_interactions['InteractionType'] == 3).sum()) if not df_interactions.empty else 0
        total_ratings = int((df_interactions['InteractionType'] == 4).sum()) if not df_interactions.empty else 0

        avg_rating_given = float(round(df_ratings['RatingValue'].mean(), 2)) if not df_ratings.empty else 0.0

        # Category interest breakdown
        top_categories = []
        top_purchased_categories = []
        
        if not df_interactions.empty:
            cat_grouped = df_interactions.groupby(['CategoryId', 'CategoryName']).size().reset_index(name='count')
            total_cat_count = cat_grouped['count'].sum()
            cat_grouped['percentage'] = (cat_grouped['count'] / total_cat_count * 100).round(2)
            cat_grouped = cat_grouped.sort_values(by='count', ascending=False)

            for _, row in cat_grouped.iterrows():
                top_categories.append({
                    "categoryId": int(row['CategoryId']),
                    "categoryName": row['CategoryName'],
                    "interactionCount": int(row['count']),
                    "percentage": float(row['percentage'])
                })

            # Purchased categories breakdown
            purchases_df = df_interactions[df_interactions['InteractionType'] == 3]
            if not purchases_df.empty:
                p_cat_grouped = purchases_df.groupby(['CategoryId', 'CategoryName']).size().reset_index(name='purchaseCount')
                p_cat_grouped = p_cat_grouped.sort_values(by='purchaseCount', ascending=False)
                for _, row in p_cat_grouped.iterrows():
                    top_purchased_categories.append({
                        "categoryId": int(row['CategoryId']),
                        "categoryName": row['CategoryName'],
                        "purchaseCount": int(row['purchaseCount'])
                    })

        # Price Preference & Spending Habits
        price_preference = {
            "minPriceInteracted": float(round(df_interactions['ProductPrice'].min(), 2)) if not df_interactions.empty else 0.0,
            "maxPriceInteracted": float(round(df_interactions['ProductPrice'].max(), 2)) if not df_interactions.empty else 0.0,
            "avgPriceInteracted": float(round(df_interactions['ProductPrice'].mean(), 2)) if not df_interactions.empty else 0.0,
            "avgOrderValue": float(round(df_orders['TotalAmount'].mean(), 2)) if not df_orders.empty else 0.0,
            "totalOrders": len(df_orders),
            "totalSpent": float(round(df_orders['TotalAmount'].sum(), 2)) if not df_orders.empty else 0.0
        }

        # Frequently Interacted Products (Weighted score)
        frequently_interacted_products = []
        if not df_interactions.empty:
            # Assign weights for interaction types
            type_weights = {1: 1.0, 2: 3.0, 3: 5.0, 4: 1.0}
            df_calc = df_interactions.copy()
            df_calc['Weight'] = df_calc['InteractionType'].map(type_weights).fillna(1.0)
            
            prod_grouped = df_calc.groupby(['ProductId', 'ProductName', 'CategoryName', 'ProductPrice']).agg(
                totalScore=('Weight', 'sum'),
                viewCount=('InteractionType', lambda x: (x == 1).sum()),
                cartCount=('InteractionType', lambda x: (x == 2).sum()),
                purchaseCount=('InteractionType', lambda x: (x == 3).sum())
            ).reset_index()

            prod_grouped = prod_grouped.sort_values(by='totalScore', ascending=False).head(5)

            for _, row in prod_grouped.iterrows():
                frequently_interacted_products.append({
                    "productId": int(row['ProductId']),
                    "productName": row['ProductName'],
                    "categoryName": row['CategoryName'],
                    "price": float(row['ProductPrice']),
                    "totalInteractionScore": float(round(row['totalScore'], 2)),
                    "views": int(row['viewCount']),
                    "carts": int(row['cartCount']),
                    "purchases": int(row['purchaseCount'])
                })

        return {
            "status": "success",
            "user": {
                "userId": user_info['UserId'],
                "username": user_info['Username'],
                "fullName": user_info['FullName'],
                "email": user_info['Email'],
                "address": user_info['Address'],
                "role": user_info['Role']
            },
            "metrics": {
                "totalInteractions": total_interactions,
                "totalViews": total_views,
                "totalCartAdditions": total_cart_additions,
                "totalPurchases": total_purchases,
                "totalRatings": total_ratings,
                "avgRatingGiven": avg_rating_given
            },
            "topCategories": top_categories,
            "topPurchasedCategories": top_purchased_categories,
            "pricePreference": price_preference,
            "frequentlyInteractedProducts": frequently_interacted_products
        }


# Singleton instance
user_profile_analyzer = UserProfileAnalyzer()

if __name__ == "__main__":
    print("==========================================================")
    print("  TEST USER PROFILING MODULE (REAL SQL SERVER DATA)")
    print("==========================================================")
    
    test_user_id = 4  # Customer 1 in seed DB
    print(f"1. Dang phan tich ho so cho UserId = {test_user_id}...")
    profile = user_profile_analyzer.get_user_profile(test_user_id)
    
    import json
    print(json.dumps(profile, indent=2, ensure_ascii=False))
