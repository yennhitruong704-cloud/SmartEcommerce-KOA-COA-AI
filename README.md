# SmartEcommerce - Website thương mại điện tử tích hợp gợi ý sản phẩm bằng thuật toán KOA-COA

## 1. Giới thiệu đề tài

Đề tài xây dựng website bán thiết bị công nghệ **SmartEcommerce** (giao diện SmartTech) kết hợp hệ thống gợi ý sản phẩm cá nhân hóa dựa trên hành vi người dùng (xem sản phẩm, thêm vào giỏ hàng, mua hàng, đánh giá).

Hệ thống gồm 2 phần chính:
- **Web Application (`SmartEcommerce`)**: Viết bằng ASP.NET Core 8.0 MVC, xử lý nghiệp vụ bán hàng, giỏ hàng, thanh toán, quản lý đơn hàng và trang quản trị.
- **AI Service (`AI_Backend`)**: Viết bằng Python Flask, kết hợp các mô hình gợi ý (Collaborative Filtering, Content-Based, Popularity, Recency) và dùng thuật toán lai giữa Kepler (KOA) và Coati (COA) để tối ưu trọng số kết hợp.

## 2. Đường dẫn chạy Online và Tài khoản thử nghiệm

- **Website**: https://smartecommerce-koa-coa-ai.onrender.com
- **Trang quản trị AI**: https://smartecommerce-koa-coa-ai.onrender.com/AdminAi

*(Hệ thống triển khai bằng gói Free của Render nên lần đầu mở sau khi nghỉ khoảng 15 phút có thể chờ 20-30 giây để server khởi động lại).*

### Tài khoản đăng nhập thử nghiệm

| Vai trò | Tên đăng nhập | Mật khẩu | Ghi chú |
| :--- | :--- | :--- | :--- |
| Quản trị viên (Admin) | `admin1` | `Password123@` | Xem dashboard doanh thu, quản lý sản phẩm/đơn hàng/người dùng, xem thống kê và chạy tối ưu KOA-COA tại `/AdminAi` |
| Khách hàng (Customer) | `customer1` | `Password123@` | Xem gợi ý theo lịch sử tương tác, mua hàng, thanh toán COD/VietQR, theo dõi/hủy/hoàn đơn hàng |
| Khách hàng 2 (Customer) | `customer2` | `Password123@` | Tài khoản khách hàng khác để kiểm tra sự thay đổi danh sách gợi ý |

## 3. Công nghệ sử dụng

- **Backend & Frontend Web**: ASP.NET Core 8.0 MVC, Entity Framework Core 8, Razor Views, Bootstrap 5, Chart.js
- **AI Backend**: Python 3.10+, Flask, NumPy, Pandas, Scikit-learn, PyODBC
- **Cơ sở dữ liệu**: SQL Server (`SmartEcommerceDb`)

## 4. Các chức năng chính

### Phía khách hàng
- Xem danh sách sản phẩm gợi ý cá nhân hóa ở đầu trang chủ kèm lý do gợi ý, chỉ đề xuất sản phẩm còn hàng trong kho.
- Tìm kiếm sản phẩm, lọc theo danh mục, thương hiệu, khoảng giá và sắp xếp theo giá/đánh giá.
- Xem chi tiết sản phẩm, chuyển ảnh xem trước, chọn phiên bản/màu sắc, gửi đánh giá và nhận xét.
- Quản lý giỏ hàng, nhập mã giảm giá (`SMARTTECH10`, `KOACOA`), đặt hàng thanh toán tiền mặt (COD) hoặc chuyển khoản qua mã VietQR.
- Theo dõi tiến trình đơn hàng, hủy đơn hàng (chọn lý do hủy) và gửi yêu cầu hoàn trả hàng trong 30 ngày (tự động hoàn lại số lượng tồn kho).

### Phía quản trị viên (Admin)
- Thống kê tổng doanh thu, số lượng đơn hàng theo trạng thái và xem trước giao diện cửa hàng trên Dashboard (`/Admin/Dashboard`).
- Thêm, sửa, ẩn/hiện sản phẩm có khung xem trước thẻ sản phẩm trước khi lưu.
- Quản lý danh sách đơn hàng, cập nhật trạng thái đơn và quản lý tài khoản người dùng.
- Theo dõi biểu đồ hội tụ Fitness, tỷ trọng trọng số $W_1..W_4$ và chạy huấn luyện lại KOA-COA tại `/AdminAi`.

## 5. Cấu trúc thư mục

```text
SmartEcommerce/          # Mã nguồn Web ASP.NET Core 8.0 MVC
  ├── Controllers/       # Home, Product, Cart, Order, Account, Admin, AdminAi
  ├── Models/            # Các entity ánh xạ bảng SQL Server
  ├── Services/          # RecommendationService, InteractionService
  ├── Helpers/           # Xử lý ảnh sản phẩm và chuẩn hóa dữ liệu hiển thị
  ├── Views/             # Các trang giao diện Razor (.cshtml)
  └── wwwroot/css/       # File giao diện site.css
AI_Backend/              # Service gợi ý Python Flask (port 5000)
  ├── app.py             # API /api/recommend, /api/ai-metrics, /api/retrain
  ├── data_loader.py     # Đọc dữ liệu tương tác từ SQL Server
  ├── recommendation/    # Mô hình gợi ý lai ghép
  ├── optimization/      # Thuật toán tối ưu KOA và COA
  └── config/            # Lưu bộ trọng số sau khi tối ưu
Database/                # Script khởi tạo CSDL và dữ liệu mẫu
  ├── 01_CreateDatabase.sql
  ├── 02_SeedData.sql
  └── 03_Verification.sql
start_he_thong.bat       # File chạy nhanh cả AI Backend và Web
stop_he_thong.bat        # File dừng chương trình
```

## 6. Hướng dẫn cài đặt và chạy chương trình

### Yêu cầu môi trường
- .NET 8.0 SDK
- Python 3.10 trở lên
- Microsoft SQL Server và ODBC Driver 17 for SQL Server

### Bước 1: Tạo cơ sở dữ liệu
1. Mở SQL Server Management Studio (SSMS) và kết nối SQL Server local.
2. Chạy lần lượt 2 file trong thư mục `Database/`:
   - `Database/01_CreateDatabase.sql` (tạo database `SmartEcommerceDb` và các bảng)
   - `Database/02_SeedData.sql` (nạp dữ liệu mẫu gồm 10 danh mục, 100 sản phẩm, 50 tài khoản và dữ liệu tương tác)
3. Kiểm tra lại chuỗi kết nối `DefaultConnection` trong `SmartEcommerce/appsettings.json` cho khớp tên server SQL trên máy.

### Bước 2: Cài đặt thư viện Python
```bash
cd AI_Backend
pip install -r requirements.txt
```

### Bước 3: Chạy hệ thống
Có thể chạy nhanh bằng file `start_he_thong.bat` ở thư mục gốc, hoặc mở 2 cửa sổ terminal chạy riêng từng phần:

Chạy AI Backend (port 5000):
```bash
cd AI_Backend
python app.py
```

Chạy Web MVC (port 5001):
```bash
cd SmartEcommerce
dotnet run
```

Sau khi cả hai đã khởi động, mở trình duyệt tại địa chỉ `http://localhost:5001`.
