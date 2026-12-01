import sys
import os
import re
import pandas as pd
from database import engine

class SmartSearchEngine:
    """
    Phase 11: Rule-Based & Regex Natural Language Query Parser for Vietnamese E-Commerce.
    Parses natural query strings like "Laptop dưới 20 triệu để lập trình" into Category, Price, and Keywords.
    """
    def __init__(self, db_engine=None):
        self.engine = db_engine or engine
        self.category_alias_map = {
            "laptop": [1, "Laptop"],
            "máy tính xách tay": [1, "Laptop"],
            "macbook": [1, "Laptop"],
            "bàn phím": [3, "Bàn phím"],
            "keyboard": [3, "Bàn phím"],
            "chuột": [4, "Chuột"],
            "mouse": [4, "Chuột"],
            "màn hình": [5, "Màn hình"],
            "monitor": [5, "Màn hình"],
            "tai nghe": [6, "Tai nghe"],
            "headphone": [6, "Tai nghe"],
            "airpods": [6, "Tai nghe"]
        }

    def parse_query(self, query_text: str) -> dict:
        q = query_text.lower().strip()

        matched_cat_id = None
        matched_cat_name = None

        # 1. Detect Category
        for keyword, meta in self.category_alias_map.items():
            if keyword in q:
                matched_cat_id = meta[0]
                matched_cat_name = meta[1]
                break

        # 2. Detect Price Range
        min_price = 0.0
        max_price = None

        # Pattern: dưới/tối đa X triệu
        under_match = re.search(r'(?:dưới|tối đa|nhỏ hơn|<|dap)\s*(\d+(?:\.\d+)?)\s*(tr|triệu|k)', q)
        if under_match:
            val = float(under_match.group(1))
            unit = under_match.group(2)
            max_price = val * 1000000.0 if 'tr' in unit else val * 1000.0

        # Pattern: trên/lớn hơn X triệu
        over_match = re.search(r'(?:trên|lớn hơn|từ|>)\s*(\d+(?:\.\d+)?)\s*(tr|triệu|k)', q)
        if over_match and not under_match:
            val = float(over_match.group(1))
            unit = over_match.group(2)
            min_price = val * 1000000.0 if 'tr' in unit else val * 1000.0

        # Pattern: từ X đến Y triệu
        range_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:đến|-|tới)\s*(\d+(?:\.\d+)?)\s*(tr|triệu)', q)
        if range_match:
            min_price = float(range_match.group(1)) * 1000000.0
            max_price = float(range_match.group(2)) * 1000000.0

        # 3. Detect Keywords
        stopwords = ["dưới", "trên", "từ", "đến", "triệu", "tr", "cho", "để", "tìm", "cần", "mua", "loại", "laptop", "bàn phím", "chuột", "màn hình", "tai nghe"]
        words = [w for w in q.split() if w not in stopwords and not w.isdigit()]

        return {
            "originalQuery": query_text,
            "categoryId": matched_cat_id,
            "categoryName": matched_cat_name,
            "minPrice": min_price,
            "maxPrice": max_price,
            "keywords": words
        }

    def search(self, query_text: str = None, query: str = None, top_n: int = 10) -> dict:
        q_str = query or query_text or ""
        parsed = self.parse_query(q_str)
        
        where_clauses = ["p.IsActive = 1"]
        params = {}

        if parsed["categoryId"]:
            where_clauses.append("p.CategoryId = :cid")
            params["cid"] = parsed["categoryId"]

        if parsed["minPrice"] > 0:
            where_clauses.append("p.Price >= :min_p")
            params["min_p"] = parsed["minPrice"]

        if parsed["maxPrice"]:
            where_clauses.append("p.Price <= :max_p")
            params["max_p"] = parsed["maxPrice"]

        where_sql = " AND ".join(where_clauses)
        sql = f"""
            SELECT p.ProductId, p.Name, p.Price, p.Stock, p.CategoryId, c.Name AS CategoryName
            FROM Products p
            LEFT JOIN Categories c ON p.CategoryId = c.CategoryId
            WHERE {where_sql}
        """

        try:
            from sqlalchemy import text
            df = pd.read_sql(text(sql), con=self.engine, params=params)
        except Exception as e:
            print(f"Error executing smart search query: {e}")
            df = pd.DataFrame()

        products = []
        for idx, row in df.iterrows():
            products.append({
                "productId": int(row['ProductId']),
                "productName": row['Name'],
                "categoryName": row['CategoryName'] or "N/A",
                "price": float(row['Price']),
                "searchRank": idx + 1
            })

        return {
            "query": query_text,
            "parsedIntent": parsed,
            "totalMatches": len(products),
            "products": products[:top_n]
        }

smart_search_engine = SmartSearchEngine()
