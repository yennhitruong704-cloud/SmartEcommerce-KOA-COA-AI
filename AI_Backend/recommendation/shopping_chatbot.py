import re
import pandas as pd
from sqlalchemy import text
from database import engine
from recommendation.smart_search import smart_search_engine

class ShoppingChatbotEngine:
    def __init__(self):
        pass

    def process_message(self, message: str, user_id: int = None) -> dict:
        """
        Processes incoming user message without hallucination.
        Queries real SQL Server database for product, stock, price, or order status.
        """
        msg_lower = message.strip().lower()

        # Intent 1: Check Order Status
        if any(kw in msg_lower for kw in ["đơn hàng", "don hang", "kiểm tra đơn", "trạng thái đơn", "mã đơn"]):
            return self._handle_order_query(message, user_id)

        # Intent 2: Website Policy & Help
        if any(kw in msg_lower for kw in ["thanh toán", "đổi trả", "giao hàng", "chính sách", "liên hệ", "hướng dẫn"]):
            return self._handle_policy_help(msg_lower)

        # Intent 3: Stock / Price Specific Query
        if any(kw in msg_lower for kw in ["còn hàng không", "giá bao nhiêu", "tồn kho", "bao nhiêu tiền"]):
            return self._handle_stock_price_query(message)

        # Intent 4: Search & Recommendation Query (Default fallback for shopping assistance)
        return self._handle_search_recommendation(message, user_id)

    def _handle_order_query(self, message: str, user_id: int) -> dict:
        if not user_id:
            return {
                "intent": "ORDER_TRACKING",
                "reply": "Bạn vui lòng đăng nhập để kiểm tra trạng thái các đơn hàng của mình nhé!",
                "products": []
            }

        try:
            with engine.connect() as conn:
                query = text("""
                    SELECT TOP 3 Id, TotalAmount, Status, CreatedAt
                    FROM Orders
                    WHERE UserId = :uid
                    ORDER BY CreatedAt DESC
                """)
                df = pd.read_sql(query, con=conn, params={"uid": user_id})

            if df.empty:
                return {
                    "intent": "ORDER_TRACKING",
                    "reply": "Bạn chưa có đơn hàng nào trong hệ thống.",
                    "products": []
                }

            order_summaries = []
            for _, r in df.iterrows():
                order_id, total, status = r['Id'], r['TotalAmount'], r['Status']
                order_summaries.append(f"• Đơn hàng #{order_id}: {total:,.0f}đ - Trạng thái: {status}")

            reply_text = "Dưới đây là thông tin đơn hàng mới nhất của bạn:\n" + "\n".join(order_summaries)
            return {
                "intent": "ORDER_TRACKING",
                "reply": reply_text,
                "products": []
            }
        except Exception as e:
            return {
                "intent": "ORDER_TRACKING",
                "reply": f"Không thể tra cứu đơn hàng: {str(e)}",
                "products": []
            }

    def _handle_stock_price_query(self, message: str) -> dict:
        # Clean query to extract search keywords
        clean_kw = re.sub(r'(còn hàng không|giá bao nhiêu|tồn kho|bao nhiêu tiền|\?)', '', message, flags=re.IGNORECASE).strip()

        if len(clean_kw) < 2:
            return {
                "intent": "STOCK_PRICE",
                "reply": "Vui lòng cung cấp tên sản phẩm bạn cần hỏi giá hoặc kiểm tra tồn kho.",
                "products": []
            }

        try:
            with engine.connect() as conn:
                query = text("""
                    SELECT TOP 5 ProductId, Name, Price, StockQuantity
                    FROM Products
                    WHERE Name LIKE :kw
                """)
                df = pd.read_sql(query, con=conn, params={"kw": f"%{clean_kw}%"})

            if df.empty:
                return {
                    "intent": "STOCK_PRICE",
                    "reply": f"Rất tiếc, hệ thống không tìm thấy sản phẩm nào phù hợp với từ khóa '{clean_kw}'.",
                    "products": []
                }

            products = []
            reply_lines = [f"Thông tin giá và tồn kho thực tế trong hệ thống:"]
            for _, r in df.iterrows():
                p_id, name, price, stock = int(r['ProductId']), r['Name'], float(r['Price']), int(r['StockQuantity'])
                stock_str = f"Còn {stock} sản phẩm" if stock > 0 else "Hết hàng"
                reply_lines.append(f"• [{p_id}] {name}: {price:,.0f}đ ({stock_str})")
                products.append({
                    "productId": p_id,
                    "name": name,
                    "price": price,
                    "stock": stock
                })

            return {
                "intent": "STOCK_PRICE",
                "reply": "\n".join(reply_lines),
                "products": products
            }
        except Exception as e:
            return {
                "intent": "STOCK_PRICE",
                "reply": f"Lỗi tra cứu thông tin sản phẩm: {str(e)}",
                "products": []
            }

    def _handle_policy_help(self, msg_lower: str) -> dict:
        if "thanh toán" in msg_lower:
            reply = "Website hỗ trợ thanh toán qua VNPay, Thẻ ATM/Visa, và Thanh toán khi nhận hàng (COD)."
        elif "đổi trả" in msg_lower:
            reply = "Chính sách đổi trả: Hỗ trợ đổi trả miễn phí trong 7 ngày nếu sản phẩm có lỗi từ nhà sản xuất."
        elif "giao hàng" in msg_lower:
            reply = "Thời gian giao hàng từ 1-3 ngày làm việc đối với nội thành và 3-5 ngày đối với các tỉnh thành khác."
        else:
            reply = "SmartEcommerce hỗ trợ tư vấn 24/7. Bạn có thể hỏi về tư vấn chọn sản phẩm, kiểm tra đơn hàng hoặc chính sách mua hàng."

        return {
            "intent": "POLICY_HELP",
            "reply": reply,
            "products": []
        }

    def _handle_search_recommendation(self, message: str, user_id: int) -> dict:
        # Utilize smart search to parse query filters accurately
        search_result = smart_search_engine.search(query=message, top_n=5)
        matched_products = search_result.get("products", [])

        if matched_products:
            reply_lines = [f"Tôi đã tìm thấy {len(matched_products)} sản phẩm phù hợp với nhu cầu của bạn:"]
            for p in matched_products:
                name = p.get('productName') or p.get('name', 'Sản phẩm')
                price = float(p.get('price', 0))
                cat = p.get('categoryName', 'N/A')
                reply_lines.append(f"• {name} - Giá: {price:,.0f}đ (Danh mục: {cat})")
            return {
                "intent": "SEARCH_RECOMMEND",
                "reply": "\n".join(reply_lines),
                "parsedQuery": search_result.get("parsedQuery"),
                "products": matched_products
            }
        else:
            return {
                "intent": "SEARCH_RECOMMEND",
                "reply": "Tôi chưa tìm thấy sản phẩm nào khớp chính xác với mô tả của bạn. Bạn có thể thử tìm với từ khóa tổng quát hơn (VD: 'Laptop i7', 'Điện thoại dưới 10 triệu').",
                "products": []
            }

shopping_chatbot_engine = ShoppingChatbotEngine()
