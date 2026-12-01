import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

class CollaborativeFilteringRecommender:
    def __init__(self, k_neighbors=5, similarity_threshold=0.1):
        self.k_neighbors = k_neighbors
        self.similarity_threshold = similarity_threshold
        self.user_similarity_df = None
        self.user_product_matrix = None

    def fit(self, matrix: pd.DataFrame):
        """
        Fit Collaborative Filtering model by computing User-User Cosine Similarity matrix.
        """
        self.user_product_matrix = matrix
        if matrix.empty:
            return

        # Compute Cosine Similarity between users
        sim_matrix = cosine_similarity(matrix.values)
        self.user_similarity_df = pd.DataFrame(
            sim_matrix,
            index=matrix.index,
            columns=matrix.index
        )

    def predict_top_n(self, user_id: int, top_n: int = 5):
        """
        Predict Top-N un-interacted product recommendations for a target user.
        """
        if self.user_product_matrix is None or user_id not in self.user_product_matrix.index:
            # Fallback to popular items if user is new (Cold Start)
            if self.user_product_matrix is not None and not self.user_product_matrix.empty:
                popular_products = self.user_product_matrix.sum(axis=0).sort_values(ascending=False)
                return popular_products.head(top_n).index.tolist()
            return []

        # Get target user's interaction vector
        user_vector = self.user_product_matrix.loc[user_id]
        
        # Get products the user has NOT interacted with yet
        unseen_products = user_vector[user_vector == 0].index

        if len(unseen_products) == 0:
            return []

        # Find top K most similar users (excluding the user themselves)
        sim_scores = self.user_similarity_df.loc[user_id].drop(user_id)
        
        # Filter by similarity threshold
        filtered_sim_scores = sim_scores[sim_scores >= self.similarity_threshold]
        
        if filtered_sim_scores.empty:
            # Fallback to most popular products among unseen products
            popular = self.user_product_matrix[unseen_products].sum(axis=0).sort_values(ascending=False)
            return popular.head(top_n).index.tolist()

        top_k_users = filtered_sim_scores.nlargest(self.k_neighbors)

        # Compute predicted score for each unseen product
        predicted_scores = {}
        for prod in unseen_products:
            # Interaction scores of top-K users for product prod
            ratings_k = self.user_product_matrix.loc[top_k_users.index, prod]
            sim_k = top_k_users.values

            # Weighted sum formula: Sum(sim * score) / Sum(sim)
            sim_sum = np.sum(sim_k)
            if sim_sum > 0:
                pred_score = np.dot(sim_k, ratings_k.values) / sim_sum
            else:
                pred_score = 0.0

            predicted_scores[prod] = pred_score

        # Sort products by predicted score descending
        sorted_recommendations = sorted(predicted_scores.items(), key=lambda x: x[1], reverse=True)
        
        # Extract product IDs
        recommended_ids = [prod_id for prod_id, score in sorted_recommendations[:top_n]]
        return recommended_ids
