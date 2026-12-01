-- ============================================================================
-- PROJECT: E-Commerce Product Recommendation System (KOA + COA + CF)
-- SCRIPT 02: REALISTIC SEED DATA GENERATION (SQL SERVER)
-- ============================================================================

USE SmartEcommerceDb;
GO

SET NOCOUNT ON;
BEGIN TRANSACTION;

PRINT '1. Seeding Categories...';
INSERT INTO dbo.Categories (Name, Description, IsActive, CreatedAt) VALUES
(N'Điện thoại', N'Điện thoại thông minh, Smartphone cao cấp và phổ thông', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Laptop', N'Máy tính xách tay văn phòng, đồ họa, gaming', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Máy tính bảng', N'Tablet phục vụ học tập, giải trí và công việc', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Tai nghe', N'Tai nghe Bluetooth, True Wireless, tai nghe Gaming', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Bàn phím', N'Bàn phím cơ, bàn phím không dây, bàn phím văn phòng', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Chuột', N'Chuột không dây, chuột Gaming DPI cao, chuột Ergonomic', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Màn hình', N'Màn hình 4K, Màn hình Gaming 144Hz-240Hz, Màn hình đồ họa', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Phụ kiện máy tính', N'Bế tản nhiệt, Hub USB-C, Webcam, Ô cứng di động', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Thiết bị mạng', N'Router Wi-Fi 6, Bộ phát Wi-Fi Mesh, Card mạng, Switch', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'Phụ kiện điện thoại', N'Sạc nhanh, Pin dự phòng, Cáp dữ liệu, Ốp lưng, Kính cường lực', 1, DATEADD(MONTH, -12, SYSDATETIME()));

PRINT '2. Seeding Users (3 Admins + 47 Customers)...';
-- Standard Dev Password Hash for 'Password123@': AQAAAAIAAYagAAAAEO9... or SHA256 string
DECLARE @DevPasswordHash NVARCHAR(255) = N'AQAAAAIAAYagAAAAEG3gXZ/vjN0H7yB9q2V0W7L1yR3z8M5N6P7Q8R9S0T1U2V3W4X5Y6Z7=';

-- Admins
INSERT INTO dbo.Users (Username, PasswordHash, FullName, Email, PhoneNumber, Address, Role, IsActive, CreatedAt) VALUES
(N'admin1', @DevPasswordHash, N'Quản trị viên Hệ thống 1', N'admin1@smartecom.vn', N'0901000001', N'TP. Hồ Chí Minh', N'Admin', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'admin2', @DevPasswordHash, N'Quản trị viên Hệ thống 2', N'admin2@smartecom.vn', N'0901000002', N'Hà Nội', N'Admin', 1, DATEADD(MONTH, -12, SYSDATETIME())),
(N'admin3', @DevPasswordHash, N'Quản trị viên Hệ thống 3', N'admin3@smartecom.vn', N'0901000003', N'Đà Nẵng', N'Admin', 1, DATEADD(MONTH, -12, SYSDATETIME()));

-- Customers (47 Users)
DECLARE @u INT = 1;
WHILE @u <= 47
BEGIN
    DECLARE @uName NVARCHAR(50) = N'customer' + CAST(@u AS NVARCHAR(10));
    DECLARE @fName NVARCHAR(100) = N'Khách hàng ' + CAST(@u AS NVARCHAR(10));
    DECLARE @email NVARCHAR(100) = N'customer' + CAST(@u AS NVARCHAR(10)) + N'@gmail.com';
    DECLARE @phone NVARCHAR(20) = N'098' + RIGHT(N'0000000' + CAST(@u AS NVARCHAR(10)), 7);
    DECLARE @city NVARCHAR(100) = CASE (@u % 5)
        WHEN 0 THEN N'TP. Hồ Chí Minh'
        WHEN 1 THEN N'Hà Nội'
        WHEN 2 THEN N'Đà Nẵng'
        WHEN 3 THEN N'Cần Thơ'
        ELSE N'Hải Phòng'
    END;

    INSERT INTO dbo.Users (Username, PasswordHash, FullName, Email, PhoneNumber, Address, Role, IsActive, CreatedAt)
    VALUES (@uName, @DevPasswordHash, @fName, @email, @phone, @city, N'Customer', 1, DATEADD(DAY, - (365 - (@u * 7)), SYSDATETIME()));

    SET @u = @u + 1;
END;

PRINT '3. Seeding Products (100 products across 10 categories)...';

-- Category 1: Điện thoại (ProductId 1..10)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(1, N'iPhone 15 Pro Max 256GB', 32990000, N'Flagship Apple chip A17 Pro, vỏ Titanium', N'/images/products/iphone15promax.jpg', 45, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'iPhone 15 128GB', 20490000, N'Màn hình Dynamic Island, Camera 48MP', N'/images/products/iphone15.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'Samsung Galaxy S24 Ultra 512GB', 31990000, N'Galaxy AI, Snap 8 Gen 3, Bút S-Pen', N'/images/products/s24ultra.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'Samsung Galaxy S24 Plus 256GB', 22990000, N'Màn hình QHD+ 120Hz, Galaxy AI', N'/images/products/s24plus.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'Xiaomi 14 Ultra 512GB', 29990000, N'Ống kính Leica Summilux quad-camera', N'/images/products/xiaomi14ultra.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'Xiaomi 14 256GB', 18990000, N'Thiết kế nhỏ gọn, camera Leica', N'/images/products/xiaomi14.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'OPPO Find N3 Flip 256GB', 19990000, N'Điện thoại gập thời trang, camera Hasselblad', N'/images/products/oppofindn3flip.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'OPPO Reno11 Pro 5G', 11990000, N'Chuyên gia chân dung, sạc nhanh 80W', N'/images/products/reno11pro.jpg', 55, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'Realme GT 5G 256GB', 10490000, N'Hiệu năng gaming cực đỉnh, sạc 100W', N'/images/products/realmegt.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(1, N'Vivo X100 Pro 512GB', 24990000, N'Ống kính ZEISS APO, Dimensity 9300', N'/images/products/vivox100pro.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 2: Laptop (ProductId 11..20)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(2, N'MacBook Pro 14 M3 Pro 18GB/512GB', 49990000, N'Chip M3 Pro mạnh mẽ, màn hình Liquid Retina XDR', N'/images/products/macbookpro14m3.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'MacBook Air 13 M2 8GB/256GB', 24990000, N'Thiết kế siêu mỏng nhẹ, pin 18 tiếng', N'/images/products/macbookairm2.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'ASUS ROG Strix G16 i7-13650HX/RTX 4060', 36990000, N'Laptop Gaming chuyên nghiệp, màn 165Hz', N'/images/products/rogstrixg16.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'ASUS Zenbook 14 OLED Ultra 7', 28990000, N'Màn hình OLED 3K, mỏng nhẹ cao cấp', N'/images/products/zenbook14oled.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'Dell XPS 13 9315 i7-1250U/16GB', 33990000, N'Ultrabook sang trọng, viền màn hình siêu mỏng', N'/images/products/dellxps13.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'Dell Gaming G15 5530 i5-13450HX/RTX 3050', 20990000, N'Laptop Gaming quốc dân, tản nhiệt hiệu quả', N'/images/products/dellg15.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'Lenovo Legion Slim 5 R7-7840HS/RTX 4060', 32990000, N'Gaming mỏng nhẹ, màn 2.5K 165Hz 100% sRGB', N'/images/products/legionslim5.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'Lenovo ThinkPad X1 Carbon Gen 11 i7', 42990000, N'Laptop doanh nhân đỉnh cao, bàn phím gõ êm', N'/images/products/thinkpadx1carbon.jpg', 12, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'HP Spectre x360 14 OLED i7-1355U', 38990000, N'Laptop xoay gập 360 độ kèm bút cảm ứng', N'/images/products/hpspectrex360.jpg', 18, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(2, N'Acer Nitro 16 Phoenix R7-7840HS/RTX 4050', 25990000, N'Vua tản nhiệt phân khúc tầm trung', N'/images/products/acernitro16.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 3: Máy tính bảng (ProductId 21..30)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(3, N'iPad Pro 11 M2 Wi-Fi 128GB', 20990000, N'Màn hình ProMotion 120Hz, chip M2 siêu mạnh', N'/images/products/ipadpro11m2.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'iPad Air 5 M1 Wi-Fi 64GB', 13990000, N'Thiết kế tràn viền, chip M1 cân mọi tác vụ', N'/images/products/ipadair5.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'iPad Gen 10 10.9 inch Wi-Fi 64GB', 9990000, N'Nhiều màu sắc trẻ trung, cổng USB-C', N'/images/products/ipadgen10.jpg', 70, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'Samsung Galaxy Tab S9 Ultra 256GB', 26990000, N'Màn hình 14.6 inch AMOLED, chống nước IP68', N'/images/products/tabs9ultra.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'Samsung Galaxy Tab S9 FE 128GB', 9490000, N'Bút S-Pen tặng kèm, kháng nước bụi tốt', N'/images/products/tabs9fe.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'Xiaomi Pad 6 6GB/128GB', 7490000, N'Màn 144Hz 2.8K, chip Snapdragon 870', N'/images/products/xiaomipad6.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'Lenovo Tab P12 8GB/128GB', 8990000, N'Màn 3K 12.7 inch, âm thanh JBL 4 loa', N'/images/products/lenovotabp12.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'Huawei MatePad 11.5 PaperMatte', 7990000, N'Màn hình chống chói bảo vệ mắt', N'/images/products/matepad115.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'iPad Mini 6 Wi-Fi 64GB', 11990000, N'Nhỏ gọn trong tầm tay, chip A15 Bionic', N'/images/products/ipadmini6.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(3, N'Nokia T21 4GB/128GB', 3990000, N'Máy tính bảng phổ thông, pin trâu 8200mAh', N'/images/products/nokiat21.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 4: Tai nghe (ProductId 31..40)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(4, N'Apple AirPods Pro Gen 2 Type-C', 5690000, N'Chống ồn chủ động ANC 2x, chip H2', N'/images/products/airpodspro2.jpg', 80, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Apple AirPods 3 MagSafe', 4290000, N'Âm thanh không gian Spatial Audio', N'/images/products/airpods3.jpg', 90, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Sony WH-1000XM5 Black', 7990000, N'Tai nghe chụp tai chống ồn tốt nhất thế giới', N'/images/products/sonywh1000xm5.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Sony WF-1000XM5 True Wireless', 5990000, N'Âm thanh Hi-Res LDAC, chống ồn đỉnh cao', N'/images/products/sonywf1000xm5.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Marshall Major IV Wireless', 3490000, N'Thời lượng pin lên đến 80 giờ, thiết kế cổ điển', N'/images/products/marshallmajor4.jpg', 45, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Samsung Galaxy Buds2 Pro', 3190000, N'Âm thanh 24bit Hi-Fi, chống ồn thông minh', N'/images/products/buds2pro.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'SteelSeries Arctis Nova Pro Wireless', 8990000, N'Tai nghe Gaming cao cấp 2 pin sạc thay thế', N'/images/products/arctisnovapro.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Logitech G Pro X 2 LIGHTSPEED Wireless', 5490000, N'Màng loa Graphene, kết nối không dây siêu tốc', N'/images/products/gprox2.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'JBL Tour One M2 Wireless', 4990000, N'Chống ồn thích ứng, pin 50 giờ', N'/images/products/jbltouronem2.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(4, N'Soundpeats Capsule3 Pro', 1290000, N'Tai nghe giá rẻ hỗ trợ LDAC Hi-Res Audio', N'/images/products/capsule3pro.jpg', 100, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 5: Bàn phím (ProductId 41..50)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(5, N'Logitech MX Keys S Wireless', 2790000, N'Bàn phím gõ êm cho lập trình viên và văn phòng', N'/images/products/mxkeyss.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Logitech G Pro X TKL LIGHTSPEED Red Switch', 4490000, N'Bàn phím cơ Gaming không dây chuẩn thi đấu', N'/images/products/gproxtkl.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Keychron Q1 Max Gasket Mount Wireless', 4890000, N'Bàn phím cơ nhôm nguyên khối Hotswap KTT Switch', N'/images/products/keychronq1max.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Keychron K2 Pro Wireless Mechanical', 2190000, N'Layout 75% gọn nhẹ, tương thích Mac và Windows', N'/images/products/keychronk2pro.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Akko 3098B Multi-Modes World Tour Tokyo', 1890000, N'Bàn phím cơ thiết kế độc đáo, Bluetooth/2.4G', N'/images/products/akko3098b.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Razer BlackWidow V4 Pro Green Switch', 5990000, N'Bàn phím cơ Gaming LED Chroma RGB, Command Dial', N'/images/products/blackwidowv4pro.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Corsair K100 RGB Optical-Mechanical', 5290000, N'Switch quang học OPX phản hồi 0.5ms', N'/images/products/corsairk100.jpg', 18, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'FL-Esports FL980 V2 Three-Mode', 2390000, N'Bàn phím cơ gõ cực êm, stab đã cân hoàn chỉnh', N'/images/products/fl980v2.jpg', 45, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Royal Kludge RK84 RGB Wireless 75%', 1190000, N'Bàn phím cơ giá rẻ Hotswap đa kết nối', N'/images/products/rk84.jpg', 70, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(5, N'Apple Magic Keyboard with Touch ID', 3590000, N'Bàn phím Apple tích hợp cảm biến vân tay', N'/images/products/magickeyboardtouchid.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 6: Chuột (ProductId 51..60)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(6, N'Logitech MX Master 3S Wireless', 2490000, N'Chuột công thái học quiet click, con lăn MagSpeed', N'/images/products/mxmaster3s.jpg', 80, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Logitech G Pro X Superlight 2 Wireless', 3790000, N'Chuột Gaming siêu nhẹ 60g, Mắt đọc HERO 2', N'/images/products/superlight2.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Logitech G502 X PLUS LIGHTSPEED RGB', 3290000, N'Huyền thoại tái sinh, switch quang cơ Hybrid', N'/images/products/g502xplus.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Razer DeathAdder V3 Pro Wireless', 3590000, N'Chuột công thái học 63g chuẩn eSports', N'/images/products/deathadderv3pro.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Razer Basilisk V3 Pro Wireless', 3990000, N'Chuột Gaming RGB nhiều nút tùy chỉnh nhất', N'/images/products/basiliskv3pro.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Pulsar X2V2 Wireless Ultra Lightweight', 2290000, N'Chuột đối xứng siêu nhẹ 53g', N'/images/products/pulsarx2v2.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'SteelSeries Aerox 3 Wireless 2022', 1790000, N'Thiết kế tổ ong kháng nước IP54', N'/images/products/aerox3wireless.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Apple Magic Mouse Black Multi-Touch', 2390000, N'Chuột không dây cảm ứng đa điểm cho Mac', N'/images/products/magicmouseblack.jpg', 45, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Rapoo MT750S Multi-Mode Wireless', 790000, N'Chuột công thái học giá rẻ kết nối 4 thiết bị', N'/images/products/rapoomt750s.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(6, N'Corsair Dark Core RGB PRO SE Wireless', 2190000, N'Sạc không dây Qi, mắt đọc 18.000 DPI', N'/images/products/darkcorepro.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 7: Màn hình (ProductId 61..70)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(7, N'Dell UltraSharp U2723QE 27 inch 4K IPS', 12990000, N'Công nghệ IPS Black, Type-C 90W sạc laptop', N'/images/products/dellu2723qe.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'Dell UltraSharp U2424H 23.8 inch FHD 120Hz', 5690000, N'Màn hình đồ họa màu sắc chuẩn xác, 120Hz', N'/images/products/dellu2424h.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'LG UltraGear 27GR95QE-B 27" OLED 240Hz', 21990000, N'Màn hình Gaming OLED 0.03ms siêu mượt', N'/images/products/lg27gr95qe.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'LG UltraGear 24GN650-B 23.8" IPS 144Hz', 3890000, N'Màn hình Gaming bình dân bán chạy nhất', N'/images/products/lg24gn650.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'ASUS ROG Swift OLED PG27AQDM 27" 240Hz', 23990000, N'Tản nhiệt tùy chỉnh cho màn OLED đỉnh cao', N'/images/products/rogpg27aqdm.jpg', 10, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'ASUS TUF Gaming VG27AQ3A 27" 2K 180Hz', 6490000, N'Độ phân giải 2K IPS, tần số quét 180Hz', N'/images/products/tufvg27aq3a.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'Samsung Odyssey G7 32" Curved 240Hz 2K', 13490000, N'Màn hình cong 1000R gaming sống động', N'/images/products/odysseyg7.jpg', 20, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'Samsung ViewFinity S8 27" 4K IPS', 8490000, N'Màn hình chống chói Matte Display chuyên đồ họa', N'/images/products/viewfinitys8.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'BenQ ZOWIE XL2546K 24.5" TN 240Hz', 11990000, N'Màn hình thi đấu eSports CSGO/Valorant', N'/images/products/zowiexl2546k.jpg', 18, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(7, N'ViewSonic VX2758A-2K-PRO 27" 2K 170Hz', 4990000, N'Màn 2K IPS giá rẻ màu sắc đẹp', N'/images/products/viewsonicvx2758.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 8: Phụ kiện máy tính (ProductId 71..80)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(8, N'Ổ cứng SSD Samsung 990 Pro 1TB NVMe M.2', 3290000, N'Tốc độ đọc 7450 MB/s, chuẩn PCIe Gen 4.0', N'/images/products/samsung990pro1tb.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Ổ cứng di động SSD SanDisk Extreme E61 1TB', 2690000, N'Tốc độ 1050MB/s, chống nước chống va đập', N'/images/products/sandiskextreme1tb.jpg', 50, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Hub USB-C HyperDrive Ultimate 11-in-1', 2890000, N'Mở rộng cổng HDMI, VGA, SD, Ethernet, USB-A', N'/images/products/hyperdrive11in1.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Webcam Logitech C920 Pro Full HD 1080p', 1690000, N'Webcam hội họp học tập sắc nét tự động lấy nét', N'/images/products/logitechc920.jpg', 70, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Webcam StreamCam Logitech Full HD 60fps', 2990000, N'Quay video dọc/ngang 60fps cho Streamer', N'/images/products/logitechstreamcam.jpg', 30, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Giá đỡ Laptop Ergonomic nhôm nguyên khối', 450000, N'Tản nhiệt và chỉnh độ cao bảo vệ cột sống', N'/images/products/giadolaptopnhom.jpg', 120, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Đế tản nhiệt Laptop Cooler Master Notepal XL', 690000, N'Quạt 230mm tĩnh âm làm mát cực tốt', N'/images/products/notepalxl.jpg', 80, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Arm Màn hình Human Motion T6 Pro Dual', 1490000, N'Tay nâng đôi 2 màn hình trợ lực lò xo', N'/images/products/humanmotiont6pro.jpg', 45, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Micro thu âm Elgato Wave:3 Condenser', 3890000, N'Micro thu âm livestream chuyên nghiệp', N'/images/products/elgatowave3.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(8, N'Bảng vẽ điện tử Wacom Intuos Small CTL-4100', 1890000, N'Bảng vẽ đồ họa cho người mới bắt đầu', N'/images/products/wacomctl4100.jpg', 55, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 9: Thiết bị mạng (ProductId 81..90)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(9, N'Router Wi-Fi 6 TP-Link Archer AX72 AX5400', 2390000, N'Băng thông 5400Mbps, 6 ăng-ten ngoài', N'/images/products/archerax72.jpg', 40, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Bộ phát Wi-Fi Mesh TP-Link Deco X50 (3 pack)', 4990000, N'Phủ sóng toàn bộ nhà phố/biệt thự Wi-Fi 6', N'/images/products/decox50.jpg', 25, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Router ASUS ROG Rapture GT-AX6000 Gaming', 7490000, N'Router Wi-Fi 6 dual 2.5G port tối ưu Game', N'/images/products/rogax6000.jpg', 15, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Router Wi-Fi 6 Mercusys MR80X AX3000', 990000, N'Wi-Fi 6 giá rẻ cho gia đình', N'/images/products/mercusysmr80x.jpg', 80, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'USB Wi-Fi TP-Link Archer T3U Plus AC1300', 390000, N'Thu sóng Wi-Fi 2 băng tần cho máy tính bàn', N'/images/products/archert3uplus.jpg', 100, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Card mạng PCIe Wi-Fi 6E Intel AX210', 550000, N'Tích hợp Bluetooth 5.3 gắn mainboard PC', N'/images/products/intelax210.jpg', 90, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Switch TP-Link 8 Port Gigabit TL-SG108', 450000, N'Chia cổng mạng LAN vỏ kim loại bền bỉ', N'/images/products/tlsg108.jpg', 110, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Bộ phát Wi-Fi 4G TP-Link M7200 Di động', 950000, N'Lắp SIM 4G phát Wi-Fi bỏ túi du lịch', N'/images/products/tplinkm7200.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Cáp mạng Cat6 Dintek 10m đúc sẵn', 150000, N'Tốc độ 10Gbps chống nhiễu cao cấp', N'/images/products/capcat6dintek.jpg', 200, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(9, N'Bộ mở rộng sóng Wi-Fi TP-Link RE305 AC1200', 590000, N'Kích sóng Wi-Fi lên tầng 2-3', N'/images/products/tplinkre305.jpg', 75, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

-- Category 10: Phụ kiện điện thoại (ProductId 91..100)
INSERT INTO dbo.Products (CategoryId, Name, Price, Description, ImageUrl, Stock, IsActive, CreatedAt, UpdatedAt) VALUES
(10, N'Củ sạc nhanh Anker 511 Nano 3 30W Type-C', 390000, N'Siêu nhỏ gọn sạc nhanh cho iPhone/Android', N'/images/products/ankernano3.jpg', 150, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Pin dự phòng Anker MagGo 10.000mAh MagSafe', 1290000, N'Sạc không dây hít từ tính có chân chống', N'/images/products/ankermaggo10k.jpg', 80, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Pin dự phòng Baseus Blade 100W 20.000mAh', 1490000, N'Sạc siêu nhanh cho cả Laptop và Phone', N'/images/products/baseusblade100w.jpg', 60, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Cáp sạc Ugreen Type-C to Lightning MFi 1m', 220000, N'Dây bọc dù siêu bền chứng nhận Apple MFi', N'/images/products/ugreentypectolightning.jpg', 200, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Cáp sạc Ugreen 100W Type-C to Type-C 1.5m', 180000, N'Hỗ trợ PD 100W truyền dữ liệu 480Mbps', N'/images/products/ugreen100wc2c.jpg', 180, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Ốp lưng iPhone 15 Pro Max Spigen Ultra Hybrid', 490000, N'Chống va đập chuẩn quân đội Mỹ, trong suốt', N'/images/products/spigenultrahybrid.jpg', 100, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Kính cường lực iPhone 15 Pro Max Mipow Kingbull', 350000, N'Kính HD trong suốt vát viền 3D', N'/images/products/mipowkingbull.jpg', 150, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Giá đỡ điện thoại để bàn Baseus xếp gọn', 150000, N'Chất liệu hợp kim nhôm tùy chỉnh góc nghiêng', N'/images/products/giadobaseus.jpg', 250, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Thẻ nhớ MicroSD SanDisk Extreme PRO 128GB', 420000, N'Tốc độ 200MB/s chuẩn U3 V30 4K', N'/images/products/sandisk128gbv30.jpg', 120, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME()),
(10, N'Gậy chụp ảnh Gimbal DJI Osmo Mobile 6', 3290000, N'Chống rung 3 trục cho điện thoại quay Vlog', N'/images/products/djiosmomobile6.jpg', 35, 1, DATEADD(MONTH, -12, SYSDATETIME()), SYSDATETIME());

PRINT '4. Seeding Orders & OrderDetails (350+ realistic orders)...';

-- Generate orders for Customers (UserId 4 to 50)
-- Create temporal orders matching pattern clusters

DECLARE @orderId INT;
DECLARE @custUserId INT;
DECLARE @oDate DATETIME2;
DECLARE @oItemCount INT;
DECLARE @oProdId INT;
DECLARE @oPrice DECIMAL(18,2);
DECLARE @oQty INT;
DECLARE @oStatus NVARCHAR(20);
DECLARE @oTotal DECIMAL(18,2);
DECLARE @ordLoop INT = 1;

WHILE @ordLoop <= 380
BEGIN
    -- Select customer (Users 4 to 50)
    SET @custUserId = 4 + (@ordLoop % 47);
    
    -- Date distribution across 365 days
    SET @oDate = DATEADD(MINUTE, (@ordLoop * 1350) % 525600, DATEADD(MONTH, -12, SYSDATETIME()));
    
    -- Order Status: 80% Completed, 10% Shipping, 5% Confirmed, 5% Cancelled
    SET @oStatus = CASE (@ordLoop % 20)
        WHEN 0 THEN N'Cancelled'
        WHEN 1 THEN N'Confirmed'
        WHEN 2 THEN N'Shipping'
        WHEN 3 THEN N'Shipping'
        ELSE N'Completed'
    END;

    -- Insert Order header placeholder
    INSERT INTO dbo.Orders (UserId, OrderDate, TotalAmount, Status, ShippingAddress, CreatedAt)
    VALUES (@custUserId, @oDate, 0, @oStatus, N'Địa chỉ giao hàng mặc định của User ' + CAST(@custUserId AS NVARCHAR(10)), @oDate);

    SET @orderId = SCOPE_IDENTITY();
    SET @oTotal = 0;

    -- Determine items based on User Cluster Pattern
    -- Cluster 1 (User 4-13): Laptops & Accessories (Product 11-20, 41-50, 51-60, 71-80)
    -- Cluster 2 (User 14-23): Gaming (Product 13, 16, 20, 37, 38, 42, 46, 52, 53, 54, 55, 63, 64, 65, 67, 83)
    -- Cluster 3 (User 24-33): Mobile Ecosystem (Product 1-10, 21-30, 31, 32, 91-100)
    -- Cluster 4 (User 34-43): Office & Network (Product 12, 14, 41, 51, 61, 62, 81-90)
    -- Cluster 5 (User 44-50): General/Cross-category

    SET @oItemCount = 1 + (@ordLoop % 3); -- 1 to 3 items per order
    DECLARE @itemIdx INT = 1;

    WHILE @itemIdx <= @oItemCount
    BEGIN
        -- Pick cluster-based product ID
        IF @custUserId BETWEEN 4 AND 13
            SET @oProdId = CASE (@itemIdx + @ordLoop) % 4
                WHEN 0 THEN 11 + ((@ordLoop + @itemIdx) % 10) -- Laptop
                WHEN 1 THEN 41 + ((@ordLoop + @itemIdx) % 10) -- Keyboard
                WHEN 2 THEN 51 + ((@ordLoop + @itemIdx) % 10) -- Mouse
                ELSE 71 + ((@ordLoop + @itemIdx) % 10)        -- PC Accessories
            END;
        ELSE IF @custUserId BETWEEN 14 AND 23
            SET @oProdId = CASE (@itemIdx + @ordLoop) % 5
                WHEN 0 THEN 13 + ((@ordLoop) % 4 * 2)        -- Gaming Laptop (13,15,17,19)
                WHEN 1 THEN 37 + ((@ordLoop) % 2)            -- Gaming Headset
                WHEN 2 THEN 42 + ((@ordLoop) % 5)            -- Gaming Keyboard
                WHEN 3 THEN 52 + ((@ordLoop) % 4)            -- Gaming Mouse
                ELSE 63 + ((@ordLoop) % 3)                   -- Gaming Monitor
            END;
        ELSE IF @custUserId BETWEEN 24 AND 33
            SET @oProdId = CASE (@itemIdx + @ordLoop) % 4
                WHEN 0 THEN 1 + ((@ordLoop) % 10)            -- Phone
                WHEN 1 THEN 21 + ((@ordLoop) % 10)           -- Tablet
                WHEN 2 THEN 31 + ((@ordLoop) % 2)            -- AirPods
                ELSE 91 + ((@ordLoop) % 10)                  -- Phone Accessories
            END;
        ELSE IF @custUserId BETWEEN 34 AND 43
            SET @oProdId = CASE (@itemIdx + @ordLoop) % 4
                WHEN 0 THEN 41 + ((@ordLoop) % 2)            -- MX Keys
                WHEN 1 THEN 51 + ((@ordLoop) % 2)            -- MX Master
                WHEN 2 THEN 61 + ((@ordLoop) % 2)            -- Dell UltraSharp
                ELSE 81 + ((@ordLoop) % 10)                  -- Network
            END;
        ELSE
            SET @oProdId = 1 + ((@ordLoop * 7 + @itemIdx * 13) % 100); -- Cross-category

        SELECT @oPrice = Price FROM dbo.Products WHERE ProductId = @oProdId;
        SET @oQty = 1 + (@ordLoop % 2);

        INSERT INTO dbo.OrderDetails (OrderId, ProductId, Quantity, UnitPrice)
        VALUES (@orderId, @oProdId, @oQty, @oPrice);

        SET @oTotal = @oTotal + (@oQty * @oPrice);
        SET @itemIdx = @itemIdx + 1;
    END;

    -- Update Order Total Amount
    UPDATE dbo.Orders SET TotalAmount = @oTotal WHERE OrderId = @orderId;

    SET @ordLoop = @ordLoop + 1;
END;

PRINT '5. Seeding Ratings for Completed Orders...';

INSERT INTO dbo.Ratings (UserId, ProductId, RatingValue, Review, CreatedAt)
SELECT DISTINCT 
    o.UserId,
    od.ProductId,
    CASE 
        WHEN (o.OrderId + od.ProductId) % 10 = 0 THEN 3
        WHEN (o.OrderId + od.ProductId) % 7 = 0 THEN 4
        ELSE 5
    END AS RatingValue,
    N'Sản phẩm dùng tốt, đúng như mô tả và giao hàng rất nhanh!',
    DATEADD(DAY, 2, o.OrderDate)
FROM dbo.Orders o
INNER JOIN dbo.OrderDetails od ON o.OrderId = od.OrderId
WHERE o.Status = N'Completed'
  AND NOT EXISTS (
      SELECT 1 FROM dbo.Ratings r WHERE r.UserId = o.UserId AND r.ProductId = od.ProductId
  );

PRINT '6. Seeding Carts & CartItems...';
DECLARE @cUser INT = 4;
WHILE @cUser <= 50
BEGIN
    INSERT INTO dbo.Carts (UserId, CreatedAt, UpdatedAt)
    VALUES (@cUser, SYSDATETIME(), SYSDATETIME());
    
    DECLARE @cartId INT = SCOPE_IDENTITY();
    
    -- Add 1-2 items to cart for 50% of users
    IF @cUser % 2 = 0
    BEGIN
        INSERT INTO dbo.CartItems (CartId, ProductId, Quantity, AddedAt)
        VALUES 
        (@cartId, 1 + ((@cUser * 3) % 100), 1, SYSDATETIME()),
        (@cartId, 1 + ((@cUser * 7) % 100), 2, SYSDATETIME());
    END;

    SET @cUser = @cUser + 1;
END;

PRINT '7. Seeding Realistic UserInteractions (Target ~7,000+ records)...';

-- 7.1 Sync Purchase Interactions from Completed Orders (InteractionType = 3)
INSERT INTO dbo.UserInteractions (UserId, ProductId, InteractionType, InteractionScore, CreatedAt)
SELECT 
    o.UserId,
    od.ProductId,
    3 AS InteractionType, -- Purchase
    5.0 AS InteractionScore,
    o.OrderDate
FROM dbo.Orders o
INNER JOIN dbo.OrderDetails od ON o.OrderId = od.OrderId
WHERE o.Status IN (N'Completed', N'Shipping', N'Confirmed');

-- 7.2 Sync Rating Interactions from Ratings Table (InteractionType = 4)
INSERT INTO dbo.UserInteractions (UserId, ProductId, InteractionType, InteractionScore, CreatedAt)
SELECT 
    r.UserId,
    r.ProductId,
    4 AS InteractionType, -- Rating
    CAST(r.RatingValue AS FLOAT) AS InteractionScore,
    r.CreatedAt
FROM dbo.Ratings r;

-- 7.3 Generate View (Type=1) and Cart (Type=2) interactions simulating browsing history prior to purchase & general browsing
-- We generate 6 - 12 views and 2 - 4 cart events per purchase, plus independent browsing events per user cluster

DECLARE @uInter INT = 4;
WHILE @uInter <= 50
BEGIN
    -- Determine User Cluster focus
    DECLARE @primaryCategory INT;
    DECLARE @secondaryCategory INT;
    
    IF @uInter BETWEEN 4 AND 13
    BEGIN
        SET @primaryCategory = 2; -- Laptop
        SET @secondaryCategory = 5; -- Keyboard
    END
    ELSE IF @uInter BETWEEN 14 AND 23
    BEGIN
        SET @primaryCategory = 6; -- Mouse
        SET @secondaryCategory = 7; -- Monitor
    END
    ELSE IF @uInter BETWEEN 24 AND 33
    BEGIN
        SET @primaryCategory = 1; -- Phone
        SET @secondaryCategory = 10; -- Phone Acc
    END
    ELSE IF @uInter BETWEEN 34 AND 43
    BEGIN
        SET @primaryCategory = 9; -- Network
        SET @secondaryCategory = 8; -- PC Acc
    END
    ELSE
    BEGIN
        SET @primaryCategory = 3; -- Tablet
        SET @secondaryCategory = 4; -- Headphones
    END

    -- Generate ~120-160 interactions per user over the 12 month timeframe
    DECLARE @iter INT = 1;
    WHILE @iter <= 140
    BEGIN
        DECLARE @pId INT;
        DECLARE @iType INT;
        DECLARE @iScore FLOAT;
        DECLARE @iDate DATETIME2;

        -- 70% chance from preferred category, 30% random cross-category
        IF (@iter % 10) < 7
        BEGIN
            IF (@iter % 2) = 0
                SELECT TOP 1 @pId = ProductId FROM dbo.Products WHERE CategoryId = @primaryCategory ORDER BY CHECKSUM(NEWID());
            ELSE
                SELECT TOP 1 @pId = ProductId FROM dbo.Products WHERE CategoryId = @secondaryCategory ORDER BY CHECKSUM(NEWID());
        END
        ELSE
        BEGIN
            SELECT TOP 1 @pId = ProductId FROM dbo.Products ORDER BY CHECKSUM(NEWID());
        END

        -- 80% View (Type 1), 20% Cart (Type 2)
        IF (@iter % 5) = 0
        BEGIN
            SET @iType = 2; -- Cart
            SET @iScore = 3.0;
        END
        ELSE
        BEGIN
            SET @iType = 1; -- View
            SET @iScore = 1.0;
        END

        SET @iDate = DATEADD(MINUTE, (@iter * 3700 + @uInter * 123) % 525600, DATEADD(MONTH, -12, SYSDATETIME()));

        INSERT INTO dbo.UserInteractions (UserId, ProductId, InteractionType, InteractionScore, CreatedAt)
        VALUES (@uInter, @pId, @iType, @iScore, @iDate);

        SET @iter = @iter + 1;
    END;

    SET @uInter = @uInter + 1;
END;

COMMIT TRANSACTION;
PRINT 'Seed Data Insertion Completed Successfully!';
GO
