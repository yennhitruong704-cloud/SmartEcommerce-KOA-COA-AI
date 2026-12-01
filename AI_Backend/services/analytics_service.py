import sys
import os
import pandas as pd
from sqlalchemy import text
from database import engine

class AnalyticsService:
    """
    Phase 9: Recommendation Event Tracking & Analytics Service.
    Tracks IMPRESSION, CLICK, PURCHASE events and calculates CTR & Conversion Rates.
    """
    def __init__(self, db_engine=None):
        self.engine = db_engine or engine
        self._ensure_tables()

    def _ensure_tables(self):
        """
        Create RecommendationEvents table if it doesn't exist.
        """
        create_sql = """
        IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'RecommendationEvents')
        BEGIN
            CREATE TABLE RecommendationEvents (
                EventId INT IDENTITY(1,1) PRIMARY KEY,
                UserId INT NULL,
                SessionId VARCHAR(100) NULL,
                ProductId INT NOT NULL,
                EventType VARCHAR(20) NOT NULL,
                RecommendationType VARCHAR(50) NOT NULL,
                AlgorithmVersion VARCHAR(50) DEFAULT 'KOA_COA_V1',
                CreatedAt DATETIME DEFAULT GETDATE()
            );
        END;
        """
        try:
            with self.engine.begin() as conn:
                conn.execute(text(create_sql))
        except Exception as e:
            print(f"Analytics table check notice: {e}")

    def track_event(self, user_id=None, session_id=None, product_id=0, event_type="IMPRESSION", rec_type=None, recommendation_type=None):
        r_type = recommendation_type or rec_type or "HYBRID_KOA_COA"
        insert_sql = """
            INSERT INTO RecommendationEvents (UserId, SessionId, ProductId, EventType, RecommendationType, CreatedAt)
            VALUES (:uid, :sid, :pid, :etype, :rtype, GETDATE())
        """
        try:
            with self.engine.begin() as conn:
                conn.execute(text(insert_sql), {
                    "uid": user_id if user_id and user_id > 0 else None,
                    "sid": session_id or "GUEST",
                    "pid": int(product_id) if product_id else 0,
                    "etype": (event_type or "IMPRESSION").upper(),
                    "rtype": r_type
                })
            return True
        except Exception as e:
            print(f"Error tracking analytics event: {e}")
            return False

    def get_dashboard_analytics(self) -> dict:
        """
        Compute CTR, CR, and Event Totals from RecommendationEvents table.
        """
        query = """
            SELECT EventType, COUNT(*) AS EventCount 
            FROM RecommendationEvents 
            GROUP BY EventType
        """
        try:
            df = pd.read_sql(query, con=self.engine)
            counts = {row['EventType']: int(row['EventCount']) for _, row in df.iterrows()}
        except Exception:
            counts = {}

        impressions = counts.get('IMPRESSION', 0)
        clicks = counts.get('CLICK', 0)
        purchases = counts.get('PURCHASE', 0)

        ctr = float(round((clicks / max(1, impressions)) * 100, 2))
        cr = float(round((purchases / max(1, clicks)) * 100, 2))

        return {
            "totalImpressions": impressions,
            "totalClicks": clicks,
            "totalPurchases": purchases,
            "clickThroughRatePercentage": ctr,
            "conversionRatePercentage": cr,
            "aiRevenueEstimated": purchases * 2500000.0  # Estimated average order value
        }

    def get_dashboard_metrics(self) -> dict:
        return self.get_dashboard_analytics()

analytics_service = AnalyticsService()
