import sys
import pandas as pd
import numpy as np

# Ensure UTF-8 output encoding for Windows PowerShell / CMD compatibility
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')

from database import engine

# So su kien toi da duoc tinh cho moi cap (UserId, ProductId, InteractionType).
# Muc dich: tranh mot san pham duoc xem 13 lan lam lech ma tran.
MAX_EVENTS_PER_PAIR = 3


def load_active_products(in_stock_only=True):
    """
    Fetch Products with Stock, IsActive, and Category info from SQL Server SmartEcommerceDb.
    - Luon loc p.IsActive = 1.
    - Neu in_stock_only=True: chi lay cac san pham con ton kho (p.Stock > 0)
      de dam bao 100% san pham ung vien deu co the dat mua ngay.
    """
    stock_filter = "AND p.Stock > 0" if in_stock_only else ""
    query = f"""
    SELECT p.ProductId,
           p.Name,
           p.Price,
           p.Stock,
           p.IsActive,
           p.CategoryId,
           c.Name AS CategoryName
    FROM Products p
    LEFT JOIN Categories c ON p.CategoryId = c.CategoryId
    WHERE p.IsActive = 1 {stock_filter}
    """
    df = pd.read_sql(query, con=engine)
    return df


def load_user_interactions():
    """
    Fetch interaction logs of CUSTOMER accounts from SQL Server.

    - Chi lay user co Role = 'Customer' (loai Admin/staff khoi ma tran).
    - Giu nguyen cac cot can thiet cho viec tinh trong so.
    """
    query = """
    SELECT i.UserId,
           i.ProductId,
           i.InteractionType,
           i.InteractionScore,
           i.CreatedAt
    FROM UserInteractions i
    INNER JOIN Users u ON u.UserId = i.UserId
    WHERE u.Role = N'Customer'
    """
    df = pd.read_sql(query, con=engine)
    return df


def apply_event_cap(df, max_per_pair=MAX_EVENTS_PER_PAIR):
    """
    Giu toi da `max_per_pair` su kien MOI NHAT cho moi cap
    (UserId, ProductId, InteractionType).

    Vi du: user xem cung 1 san pham 13 lan -> chi tinh 3 lan gan nhat.
    """
    if df is None or df.empty or max_per_pair is None or max_per_pair <= 0:
        return df

    df = df.sort_values('CreatedAt', ascending=False, kind='mergesort')
    rank = df.groupby(['UserId', 'ProductId', 'InteractionType']).cumcount()
    return df[rank < max_per_pair].copy()


def build_matrix_from_dataframe(df, weights=None, max_per_pair=MAX_EVENTS_PER_PAIR):
    """
    Build User x Product matrix from an interaction DataFrame.

    Default weights (dung khi KOA/COA chua toi uu):
        w_view = 1.0
        w_cart = 3.0
        w_purchase = 5.0
        w_rating = 1.0 (nhan voi RatingValue)
    """
    if weights is None:
        weights = {
            1: 1.0,  # View
            2: 3.0,  # Cart
            3: 5.0,  # Purchase
            4: 1.0   # Rating multiplier
        }

    if df is None or df.empty:
        return pd.DataFrame()

    df = apply_event_cap(df, max_per_pair=max_per_pair)

    # Apply dynamic weights based on InteractionType (vectorized de chay nhanh hon)
    df = df.copy()
    itype = df['InteractionType']
    score = df['InteractionScore']
    base_weight = itype.map(weights).fillna(1.0)
    rating_multiplier = float(weights.get(4, 1.0))
    df['WeightedScore'] = np.where(itype == 4, rating_multiplier * score, base_weight)

    # Aggregate total weighted interaction score per (UserId, ProductId) pair
    aggregated = df.groupby(['UserId', 'ProductId'])['WeightedScore'].sum().reset_index()

    # Pivot into User x Product Matrix
    matrix = aggregated.pivot(index='UserId', columns='ProductId', values='WeightedScore').fillna(0.0)

    return matrix


def build_user_product_matrix(weights=None):
    """
    Load du lieu tu SQL Server va build User x Product matrix.
    """
    df = load_user_interactions()
    return build_matrix_from_dataframe(df, weights=weights)


if __name__ == "__main__":
    print("==========================================================")
    print("  KIEM TRA DATA LOADER & PIVOT USER x PRODUCT MATRIX")
    print("==========================================================")

    try:
        print("1. Dang tai danh sach san pham con ton kho (IsActive = 1 & Stock > 0)...")
        df_products = load_active_products(in_stock_only=True)
        print(f"   [OK] Co {len(df_products)} san pham dang kinh doanh va con ton kho.")

        print("\n2. Dang tai du lieu tuong tac cua Customer...")
        df_raw = load_user_interactions()
        print(f"   [OK] Da tai {len(df_raw)} ban ghi tuong tac tu SQL Server.")

        print("\n3. Dang xay dung User x Product Matrix voi trong so mac dinh...")
        matrix = build_user_product_matrix()
        print(f"   [OK] Ma tran User x Product duoc tao thanh cong!")
        print(f"   - Kich thuoc ma tran : {matrix.shape[0]} Users  x  {matrix.shape[1]} Products")
        print(" [OK] DATA LOADER HOAT DONG HOAN HAO!")

    except Exception as e:
        print(" [LOI] KHONG THE TAI DU LIEU BANG DATA LOADER!")
        print(f"   Chi tiet loi: {str(e)}")
