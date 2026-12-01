using System;
using System.Collections.Generic;
using System.Linq;
using SmartEcommerce.Models;

namespace SmartEcommerce.Data
{
    public static class CloudDbSeeder
    {
        public static void SeedIfEmpty(ApplicationDbContext db)
        {
            if (db.Categories.Any() && db.Products.Any() && db.Users.Any())
            {
                return;
            }

            var baseDate = DateTime.UtcNow.AddMonths(-6);

            var categories = new List<Category>
            {
                new() { Name = "Điện thoại", Description = "Điện thoại thông minh, Smartphone cao cấp và phổ thông", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Laptop", Description = "Máy tính xách tay văn phòng, đồ họa, gaming", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Máy tính bảng", Description = "Tablet phục vụ học tập, giải trí và công việc", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Tai nghe", Description = "Tai nghe Bluetooth, True Wireless, tai nghe Gaming", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Bàn phím", Description = "Bàn phím cơ, bàn phím không dây, bàn phím văn phòng", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Chuột", Description = "Chuột không dây, chuột Gaming DPI cao, chuột Ergonomic", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Màn hình", Description = "Màn hình 4K, Màn hình Gaming 144Hz-240Hz, Màn hình đồ họa", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Phụ kiện máy tính", Description = "Đế tản nhiệt, Hub USB-C, Webcam, Ổ cứng di động", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Thiết bị mạng", Description = "Router Wi-Fi 6, Bộ phát Wi-Fi Mesh, Card mạng, Switch", IsActive = true, CreatedAt = baseDate },
                new() { Name = "Phụ kiện điện thoại", Description = "Sạc nhanh, Pin dự phòng, Cáp dữ liệu, Ốp lưng, Kính cường lực", IsActive = true, CreatedAt = baseDate }
            };
            db.Categories.AddRange(categories);
            db.SaveChanges();

            string devHash = "AQAAAAIAAYagAAAAEG3gXZ/vjN0H7yB9q2V0W7L1yR3z8M5N6P7Q8R9S0T1U2V3W4X5Y6Z7=";
            var users = new List<User>
            {
                new() { Username = "admin1", PasswordHash = devHash, FullName = "Quản trị viên Hệ thống 1", Email = "admin1@smartecom.vn", PhoneNumber = "0901000001", Address = "TP. Hồ Chí Minh", Role = "Admin", IsActive = true, CreatedAt = baseDate },
                new() { Username = "admin2", PasswordHash = devHash, FullName = "Quản trị viên Hệ thống 2", Email = "admin2@smartecom.vn", PhoneNumber = "0901000002", Address = "Hà Nội", Role = "Admin", IsActive = true, CreatedAt = baseDate },
                new() { Username = "admin3", PasswordHash = devHash, FullName = "Quản trị viên Hệ thống 3", Email = "admin3@smartecom.vn", PhoneNumber = "0901000003", Address = "Đà Nẵng", Role = "Admin", IsActive = true, CreatedAt = baseDate }
            };

            string[] cities = { "TP. Hồ Chí Minh", "Hà Nội", "Đà Nẵng", "Cần Thơ", "Hải Phòng" };
            for (int u = 1; u <= 47; u++)
            {
                users.Add(new User
                {
                    Username = $"customer{u}",
                    PasswordHash = devHash,
                    FullName = $"Khách hàng {u}",
                    Email = $"customer{u}@gmail.com",
                    PhoneNumber = $"098{u:D7}",
                    Address = cities[u % cities.Length],
                    Role = "Customer",
                    IsActive = true,
                    CreatedAt = baseDate.AddDays(u * 2)
                });
            }
            db.Users.AddRange(users);
            db.SaveChanges();

            var productSeeds = new (int Cat, string Name, decimal Price, string Desc, int Stock)[]
            {
                (1, "iPhone 15 Pro Max 256GB", 32990000, "Flagship Apple chip A17 Pro, vỏ Titanium", 45),
                (1, "iPhone 15 128GB", 20490000, "Màn hình Dynamic Island, Camera 48MP", 60),
                (1, "Samsung Galaxy S24 Ultra 512GB", 31990000, "Galaxy AI, Snap 8 Gen 3, Bút S-Pen", 30),
                (1, "Samsung Galaxy S24 Plus 256GB", 22990000, "Màn hình QHD+ 120Hz, Galaxy AI", 50),
                (1, "Xiaomi 14 Ultra 512GB", 29990000, "Ống kính Leica Summilux quad-camera", 25),
                (1, "Xiaomi 14 256GB", 18990000, "Thiết kế nhỏ gọn, camera Leica", 40),
                (1, "OPPO Find N3 Flip 256GB", 19990000, "Điện thoại gập thời trang, camera Hasselblad", 20),
                (1, "OPPO Reno11 Pro 5G", 11990000, "Chuyên gia chân dung, sạc nhanh 80W", 55),
                (1, "Realme GT 5G 256GB", 10490000, "Hiệu năng gaming cực đỉnh, sạc 100W", 35),
                (1, "Vivo X100 Pro 512GB", 24990000, "Ống kính ZEISS APO, Dimensity 9300", 15),

                (2, "MacBook Pro 14 M3 Pro 18GB/512GB", 49990000, "Chip M3 Pro mạnh mẽ, màn hình Liquid Retina XDR", 20),
                (2, "MacBook Air 13 M2 8GB/256GB", 24990000, "Thiết kế siêu mỏng nhẹ, pin 18 tiếng", 40),
                (2, "ASUS ROG Strix G16 i7-13650HX/RTX 4060", 36990000, "Laptop Gaming chuyên nghiệp, màn 165Hz", 25),
                (2, "ASUS Zenbook 14 OLED Ultra 7", 28990000, "Màn hình OLED 3K, mỏng nhẹ cao cấp", 30),
                (2, "Dell XPS 13 9315 i7-1250U/16GB", 33990000, "Ultrabook sang trọng, viền màn hình siêu mỏng", 15),
                (2, "Dell Gaming G15 5530 i5-13450HX/RTX 3050", 20990000, "Laptop Gaming quốc dân, tản nhiệt hiệu quả", 35),
                (2, "Lenovo Legion Slim 5 R7-7840HS/RTX 4060", 32990000, "Gaming mỏng nhẹ, màn 2.5K 165Hz 100% sRGB", 20),
                (2, "Lenovo ThinkPad X1 Carbon Gen 11 i7", 42990000, "Laptop doanh nhân đỉnh cao, bàn phím gõ êm", 12),
                (2, "HP Spectre x360 14 OLED i7-1355U", 38990000, "Laptop xoay gập 360 độ kèm bút cảm ứng", 18),
                (2, "Acer Nitro 16 Phoenix R7-7840HS/RTX 4050", 25990000, "Vua tản nhiệt phân khúc tầm trung", 40),

                (3, "iPad Pro 11 M2 Wi-Fi 128GB", 20990000, "Màn hình ProMotion 120Hz, chip M2 siêu mạnh", 30),
                (3, "iPad Air 5 M1 Wi-Fi 64GB", 13990000, "Thiết kế tràn viền, chip M1 cân mọi tác vụ", 50),
                (3, "iPad Gen 10 10.9 inch Wi-Fi 64GB", 9990000, "Nhiều màu sắc trẻ trung, cổng USB-C", 70),
                (3, "Samsung Galaxy Tab S9 Ultra 256GB", 26990000, "Màn hình 14.6 inch AMOLED, chống nước IP68", 15),
                (3, "Samsung Galaxy Tab S9 FE 128GB", 9490000, "Bút S-Pen tặng kèm, kháng nước bụi tốt", 40),
                (3, "Xiaomi Pad 6 6GB/128GB", 7490000, "Màn 144Hz 2.8K, chip Snapdragon 870", 60),
                (3, "Lenovo Tab P12 8GB/128GB", 8990000, "Màn 3K 12.7 inch, âm thanh JBL 4 loa", 25),
                (3, "Huawei MatePad 11.5 PaperMatte", 7990000, "Màn hình chống chói bảo vệ mắt", 20),
                (3, "iPad Mini 6 Wi-Fi 64GB", 11990000, "Nhỏ gọn trong tầm tay, chip A15 Bionic", 35),
                (3, "Nokia T21 4GB/128GB", 3990000, "Máy tính bảng phổ thông, pin trâu 8200mAh", 50),

                (4, "Apple AirPods Pro Gen 2 Type-C", 5690000, "Chống ồn chủ động ANC 2x, chip H2", 80),
                (4, "Apple AirPods 3 MagSafe", 4290000, "Âm thanh không gian Spatial Audio", 90),
                (4, "Sony WH-1000XM5 Black", 7990000, "Tai nghe chụp tai chống ồn cao cấp", 30),
                (4, "Sony WF-1000XM5 True Wireless", 5990000, "Âm thanh Hi-Res LDAC, chống ồn đỉnh cao", 40),
                (4, "Marshall Major IV Wireless", 3490000, "Thời lượng pin lên đến 80 giờ, thiết kế cổ điển", 45),
                (4, "Samsung Galaxy Buds2 Pro", 3190000, "Âm thanh 24bit Hi-Fi, chống ồn thông minh", 60),
                (4, "SteelSeries Arctis Nova Pro Wireless", 8990000, "Tai nghe Gaming cao cấp 2 pin sạc thay thế", 15),
                (4, "Logitech G Pro X 2 LIGHTSPEED Wireless", 5490000, "Màng loa Graphene, kết nối không dây siêu tốc", 25),
                (4, "JBL Tour One M2 Wireless", 4990000, "Chống ồn thích ứng, pin 50 giờ", 35),
                (4, "Soundpeats Capsule3 Pro", 1290000, "Tai nghe hỗ trợ LDAC Hi-Res Audio", 100),

                (5, "Logitech MX Keys S Wireless", 2790000, "Bàn phím gõ êm cho lập trình viên và văn phòng", 50),
                (5, "Logitech G Pro X TKL LIGHTSPEED Red Switch", 4490000, "Bàn phím cơ Gaming không dây chuẩn thi đấu", 30),
                (5, "Keychron Q1 Max Gasket Mount Wireless", 4890000, "Bàn phím cơ nhôm nguyên khối Hotswap", 20),
                (5, "Keychron K2 Pro Wireless Mechanical", 2190000, "Layout 75% gọn nhẹ, tương thích Mac và Windows", 60),
                (5, "Akko 3098B Multi-Modes World Tour Tokyo", 1890000, "Bàn phím cơ thiết kế độc đáo, Bluetooth/2.4G", 40),
                (5, "Razer BlackWidow V4 Pro Green Switch", 5990000, "Bàn phím cơ Gaming LED Chroma RGB", 15),
                (5, "Corsair K100 RGB Optical-Mechanical", 5290000, "Switch quang học OPX phản hồi 0.5ms", 18),
                (5, "FL-Esports FL980 V2 Three-Mode", 2390000, "Bàn phím cơ gõ êm, stab cân hoàn chỉnh", 45),
                (5, "Royal Kludge RK84 RGB Wireless 75%", 1190000, "Bàn phím cơ Hotswap đa kết nối", 70),
                (5, "Apple Magic Keyboard with Touch ID", 3590000, "Bàn phím Apple tích hợp cảm biến vân tay", 35),

                (6, "Logitech MX Master 3S Wireless", 2490000, "Chuột công thái học quiet click, con lăn MagSpeed", 80),
                (6, "Logitech G Pro X Superlight 2 Wireless", 3790000, "Chuột Gaming siêu nhẹ 60g, Mắt đọc HERO 2", 40),
                (6, "Logitech G502 X PLUS LIGHTSPEED RGB", 3290000, "Switch quang cơ Hybrid, LED RGB", 35),
                (6, "Razer DeathAdder V3 Pro Wireless", 3590000, "Chuột công thái học 63g chuẩn eSports", 30),
                (6, "Razer Basilisk V3 Pro Wireless", 3990000, "Chuột Gaming RGB nhiều nút tùy chỉnh", 25),
                (6, "Pulsar X2V2 Wireless Ultra Lightweight", 2290000, "Chuột đối xứng siêu nhẹ 53g", 20),
                (6, "SteelSeries Aerox 3 Wireless 2022", 1790000, "Thiết kế tổ ong kháng nước IP54", 50),
                (6, "Apple Magic Mouse Black Multi-Touch", 2390000, "Chuột không dây cảm ứng đa điểm cho Mac", 45),
                (6, "Rapoo MT750S Multi-Mode Wireless", 790000, "Chuột công thái học kết nối 4 thiết bị", 60),
                (6, "Corsair Dark Core RGB PRO SE Wireless", 2190000, "Sạc không dây Qi, mắt đọc 18.000 DPI", 30),

                (7, "Dell UltraSharp U2723QE 27 inch 4K IPS", 12990000, "Công nghệ IPS Black, Type-C 90W sạc laptop", 25),
                (7, "Dell UltraSharp U2424H 23.8 inch FHD 120Hz", 5690000, "Màn hình đồ họa màu sắc chuẩn xác, 120Hz", 40),
                (7, "LG UltraGear 27GR95QE-B 27\" OLED 240Hz", 21990000, "Màn hình Gaming OLED 0.03ms siêu mượt", 15),
                (7, "LG UltraGear 24GN650-B 23.8\" IPS 144Hz", 3890000, "Màn hình Gaming bán chạy phân khúc phổ thông", 60),
                (7, "ASUS ROG Swift OLED PG27AQDM 27\" 240Hz", 23990000, "Tản nhiệt tùy chỉnh cho màn OLED 240Hz", 10),
                (7, "ASUS TUF Gaming VG27AQ3A 27\" 2K 180Hz", 6490000, "Độ phân giải 2K IPS, tần số quét 180Hz", 35),
                (7, "Samsung Odyssey G7 32\" Curved 240Hz 2K", 13490000, "Màn hình cong 1000R gaming sống động", 20),
                (7, "Samsung ViewFinity S8 27\" 4K IPS", 8490000, "Màn hình chống chói Matte Display chuyên đồ họa", 30),
                (7, "BenQ ZOWIE XL2546K 24.5\" TN 240Hz", 11990000, "Màn hình thi đấu eSports 240Hz", 18),
                (7, "ViewSonic VX2758A-2K-PRO 27\" 2K 170Hz", 4990000, "Màn hình 2K IPS 170Hz màu sắc chuẩn", 50),

                (8, "Ổ cứng SSD Samsung 990 Pro 1TB NVMe M.2", 3290000, "Tốc độ đọc 7450 MB/s, chuẩn PCIe Gen 4.0", 60),
                (8, "Ổ cứng di động SSD SanDisk Extreme E61 1TB", 2690000, "Tốc độ 1050MB/s, chống nước chống va đập", 50),
                (8, "Hub USB-C HyperDrive Ultimate 11-in-1", 2890000, "Mở rộng cổng HDMI, VGA, SD, Ethernet, USB-A", 40),
                (8, "Webcam Logitech C920 Pro Full HD 1080p", 1690000, "Webcam hội họp học tập sắc nét tự động lấy nét", 70),
                (8, "Webcam StreamCam Logitech Full HD 60fps", 2990000, "Quay video dọc/ngang 60fps cho Streamer", 30),
                (8, "Giá đỡ Laptop Ergonomic nhôm nguyên khối", 450000, "Tản nhiệt và chỉnh độ cao bảo vệ cột sống", 120),
                (8, "Đế tản nhiệt Laptop Cooler Master Notepal XL", 690000, "Quạt 230mm tĩnh âm làm mát tốt", 80),
                (8, "Arm Màn hình Human Motion T6 Pro Dual", 1490000, "Tay nâng đôi 2 màn hình trợ lực lò xo", 45),
                (8, "Micro thu âm Elgato Wave:3 Condenser", 3890000, "Micro thu âm livestream chuyên nghiệp", 25),
                (8, "Bảng vẽ điện tử Wacom Intuos Small CTL-4100", 1890000, "Bảng vẽ đồ họa cho thiết kế", 55),

                (9, "Router Wi-Fi 6 TP-Link Archer AX72 AX5400", 2390000, "Băng thông 5400Mbps, 6 ăng-ten ngoài", 40),
                (9, "Bộ phát Wi-Fi Mesh TP-Link Deco X50 (3 pack)", 4990000, "Phủ sóng toàn bộ nhà phố Wi-Fi 6", 25),
                (9, "Router ASUS ROG Rapture GT-AX6000 Gaming", 7490000, "Router Wi-Fi 6 dual 2.5G port tối ưu Game", 15),
                (9, "Router Wi-Fi 6 Mercusys MR80X AX3000", 990000, "Wi-Fi 6 tốc độ cao cho gia đình", 80),
                (9, "USB Wi-Fi TP-Link Archer T3U Plus AC1300", 390000, "Thu sóng Wi-Fi 2 băng tần cho máy tính bàn", 100),
                (9, "Card mạng PCIe Wi-Fi 6E Intel AX210", 550000, "Tích hợp Bluetooth 5.3 gắn mainboard PC", 90),
                (9, "Switch TP-Link 8 Port Gigabit TL-SG108", 450000, "Chia cổng mạng LAN vỏ kim loại bền bỉ", 110),
                (9, "Bộ phát Wi-Fi 4G TP-Link M7200 Di động", 950000, "Lắp SIM 4G phát Wi-Fi bỏ túi du lịch", 60),
                (9, "Cáp mạng Cat6 Dintek 10m đúc sẵn", 150000, "Tốc độ 10Gbps chống nhiễu cao cấp", 200),
                (9, "Bộ mở rộng sóng Wi-Fi TP-Link RE305 AC1200", 590000, "Kích sóng Wi-Fi lên tầng 2-3", 75),

                (10, "Củ sạc nhanh Anker 511 Nano 3 30W Type-C", 390000, "Siêu nhỏ gọn sạc nhanh cho iPhone/Android", 150),
                (10, "Pin dự phòng Anker MagGo 10.000mAh MagSafe", 1290000, "Sạc không dây hít từ tính có chân chống", 80),
                (10, "Pin dự phòng Baseus Blade 100W 20.000mAh", 1490000, "Sạc siêu nhanh cho cả Laptop và Phone", 60),
                (10, "Cáp sạc Ugreen Type-C to Lightning MFi 1m", 220000, "Dây bọc dù siêu bền chứng nhận Apple MFi", 200),
                (10, "Cáp sạc Ugreen 100W Type-C to Type-C 1.5m", 180000, "Hỗ trợ PD 100W truyền dữ liệu 480Mbps", 180),
                (10, "Ốp lưng iPhone 15 Pro Max Spigen Ultra Hybrid", 490000, "Chống va đập chuẩn quân đội Mỹ, trong suốt", 100),
                (10, "Kính cường lực iPhone 15 Pro Max Mipow Kingbull", 350000, "Kính HD trong suốt vát viền 3D", 150),
                (10, "Giá đỡ điện thoại để bàn Baseus xếp gọn", 150000, "Chất liệu hợp kim nhôm tùy chỉnh góc nghiêng", 250),
                (10, "Thẻ nhớ MicroSD SanDisk Extreme PRO 128GB", 420000, "Tốc độ 200MB/s chuẩn U3 V30 4K", 120),
                (10, "Gậy chụp ảnh Gimbal DJI Osmo Mobile 6", 3290000, "Chống rung 3 trục cho điện thoại quay Vlog", 35)
            };

            var products = new List<Product>();
            for (int i = 0; i < productSeeds.Length; i++)
            {
                var item = productSeeds[i];
                products.Add(new Product
                {
                    CategoryId = item.Cat,
                    Name = item.Name,
                    Price = item.Price,
                    Description = item.Desc,
                    ImageUrl = null,
                    Stock = item.Stock,
                    IsActive = true,
                    CreatedAt = baseDate.AddDays(i % 20),
                    UpdatedAt = DateTime.UtcNow
                });
            }
            db.Products.AddRange(products);
            db.SaveChanges();

            // Seed Carts for customers
            var customerUsers = users.Where(u => u.Role == "Customer").ToList();
            db.Carts.AddRange(customerUsers.Select(u => new Cart
            {
                UserId = u.UserId,
                CreatedAt = baseDate,
                UpdatedAt = DateTime.UtcNow
            }));
            db.SaveChanges();

            // Seed realistic Orders & OrderDetails + Interactions + Ratings
            var rng = new Random(42);
            var reviews = new[]
            {
                "Sản phẩm dùng tốt, đúng như mô tả và giao hàng rất nhanh!",
                "Đóng gói cẩn thận, thiết kế đẹp và hoạt động mượt mà.",
                "Hàng chính hãng nguyên seal, trải nghiệm sử dụng rất hài lòng.",
                "Chất lượng xứng đáng với tầm giá, sẽ ủng hộ shop lần sau.",
                "Tư vấn nhiệt tình, giao nhanh trong ngày, sản phẩm ổn định."
            };

            string[] statuses = { "Completed", "Completed", "Completed", "Completed", "Shipping", "Confirmed", "Cancelled", "Returned" };
            var interactions = new List<UserInteraction>();
            var ratingsToAdd = new List<Rating>();
            var ratingPairs = new HashSet<(int, int)>();

            for (int oIdx = 0; oIdx < 65; oIdx++)
            {
                var cust = customerUsers[oIdx % customerUsers.Count];
                var oDate = DateTime.UtcNow.AddDays(-rng.Next(1, 90));
                var st = statuses[oIdx % statuses.Length];

                // Cluster preference so KOA-COA has meaningful collaborative patterns
                int preferredCat = (cust.UserId % 4) switch
                {
                    0 => 2, // Laptop cluster (customer1 is UserId=4 -> Laptop/Keyboard/Mouse)
                    1 => 1, // Phone cluster (customer2 is UserId=5 -> Phone/Audio/Accessory)
                    2 => 4, // Audio/Tablet cluster
                    _ => 5  // Keyboard/Mouse/Monitor cluster
                };

                var candidateProds = products
                    .Where(p => p.CategoryId == preferredCat || p.CategoryId == ((preferredCat % 10) + 1))
                    .ToList();
                var p1 = candidateProds[rng.Next(candidateProds.Count)];
                int qty1 = 1 + (oIdx % 2);

                var order = new Order
                {
                    UserId = cust.UserId,
                    OrderDate = oDate,
                    TotalAmount = p1.Price * qty1,
                    Status = st,
                    ShippingAddress = $"{cust.Address} (PTTT: {(oIdx % 2 == 0 ? "Chuyển khoản Ngân hàng" : "COD")})",
                    CreatedAt = oDate
                };
                db.Orders.Add(order);
                db.SaveChanges();

                db.OrderDetails.Add(new OrderDetail
                {
                    OrderId = order.OrderId,
                    ProductId = p1.ProductId,
                    Quantity = qty1,
                    UnitPrice = p1.Price
                });

                interactions.Add(new UserInteraction { UserId = cust.UserId, ProductId = p1.ProductId, InteractionType = 1, InteractionScore = 1.0, CreatedAt = oDate.AddHours(-2) });
                interactions.Add(new UserInteraction { UserId = cust.UserId, ProductId = p1.ProductId, InteractionType = 2, InteractionScore = 3.0, CreatedAt = oDate.AddHours(-1) });
                interactions.Add(new UserInteraction { UserId = cust.UserId, ProductId = p1.ProductId, InteractionType = 3, InteractionScore = 5.0, CreatedAt = oDate });

                if (ratingPairs.Add((cust.UserId, p1.ProductId)))
                {
                    int star = rng.Next(4, 6);
                    ratingsToAdd.Add(new Rating
                    {
                        UserId = cust.UserId,
                        ProductId = p1.ProductId,
                        RatingValue = star,
                        Review = reviews[(oIdx + p1.ProductId) % reviews.Length],
                        CreatedAt = oDate.AddDays(2)
                    });
                }
            }

            // Additional view/cart interactions & product ratings across all 100 products
            foreach (var prod in products)
            {
                for (int k = 0; k < 4; k++)
                {
                    var u = customerUsers[(prod.ProductId + k * 7) % customerUsers.Count];
                    interactions.Add(new UserInteraction
                    {
                        UserId = u.UserId,
                        ProductId = prod.ProductId,
                        InteractionType = (k == 0 ? 2 : 1),
                        InteractionScore = (k == 0 ? 3.0 : 1.0),
                        CreatedAt = DateTime.UtcNow.AddDays(-rng.Next(1, 45))
                    });

                    if (k < 2 && ratingPairs.Add((u.UserId, prod.ProductId)))
                    {
                        ratingsToAdd.Add(new Rating
                        {
                            UserId = u.UserId,
                            ProductId = prod.ProductId,
                            RatingValue = (prod.ProductId + k) % 3 == 0 ? 4 : 5,
                            Review = reviews[(prod.ProductId + k) % reviews.Length],
                            CreatedAt = DateTime.UtcNow.AddDays(-rng.Next(1, 40))
                        });
                    }
                }
            }

            db.UserInteractions.AddRange(interactions);
            db.Ratings.AddRange(ratingsToAdd);
            db.SaveChanges();
        }
    }
}
