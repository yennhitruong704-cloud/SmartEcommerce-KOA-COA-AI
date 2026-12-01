-- ============================================================================
-- PROJECT: E-Commerce Product Recommendation System (KOA + COA + CF)
-- SCRIPT 03: DATABASE INTEGRITY & DATA VERIFICATION QUERIES
-- ============================================================================

USE SmartEcommerceDb;
GO

PRINT '====================================================================';
PRINT '1. TỔNG SỐ USER HỆ THỐNG';
PRINT '====================================================================';
SELECT COUNT(*) AS TotalUsers,
       SUM(CASE WHEN Role = 'Admin' THEN 1 ELSE 0 END) AS AdminCount,
       SUM(CASE WHEN Role = 'Customer' THEN 1 ELSE 0 END) AS CustomerCount,
       SUM(CASE WHEN IsActive = 1 THEN 1 ELSE 0 END) AS ActiveUsers
FROM dbo.Users;

PRINT '====================================================================';
PRINT '2. TỔNG SỐ SẢN PHẨM VÀ SỐ LƯỢNG THEO DANH MỤC';
PRINT '====================================================================';
SELECT c.CategoryId, c.Name AS CategoryName, COUNT(p.ProductId) AS TotalProducts,
       MIN(p.Price) AS MinPrice, MAX(p.Price) AS MaxPrice, AVG(p.Price) AS AvgPrice
FROM dbo.Categories c
LEFT JOIN dbo.Products p ON c.CategoryId = p.CategoryId
GROUP BY c.CategoryId, c.Name
ORDER BY c.CategoryId;

PRINT '====================================================================';
PRINT '3. TỔNG SỐ USER INTERACTIONS VÀ THỜI GIAN PHÂN BỐ';
PRINT '====================================================================';
SELECT COUNT(*) AS TotalInteractions,
       MIN(CreatedAt) AS EarliestInteraction,
       MAX(CreatedAt) AS LatestInteraction,
       DATEDIFF(DAY, MIN(CreatedAt), MAX(CreatedAt)) AS TimespanDays
FROM dbo.UserInteractions;

PRINT '====================================================================';
PRINT '4. PHÂN BỐ DỮ LIỆU TƯƠNG TÁC THEO INTERACTION TYPE';
PRINT '====================================================================';
SELECT InteractionType,
       CASE InteractionType
           WHEN 1 THEN N'View (Xem)'
           WHEN 2 THEN N'Cart (Thêm vào giỏ)'
           WHEN 3 THEN N'Purchase (Mua hàng)'
           WHEN 4 THEN N'Rating (Đánh giá)'
       END AS InteractionTypeName,
       COUNT(*) AS RecordCount,
       CAST(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM dbo.UserInteractions) AS DECIMAL(5,2)) AS Percentage
FROM dbo.UserInteractions
GROUP BY InteractionType
ORDER BY InteractionType;

PRINT '====================================================================';
PRINT '5. TOP 10 SẢN PHẨM ĐƯỢC XEM NHIỀU NHẤT';
PRINT '====================================================================';
SELECT TOP 10 p.ProductId, p.Name AS ProductName, c.Name AS CategoryName, COUNT(*) AS ViewCount
FROM dbo.UserInteractions ui
JOIN dbo.Products p ON ui.ProductId = p.ProductId
JOIN dbo.Categories c ON p.CategoryId = c.CategoryId
WHERE ui.InteractionType = 1
GROUP BY p.ProductId, p.Name, c.Name
ORDER BY ViewCount DESC;

PRINT '====================================================================';
PRINT '6. TOP 10 SẢN PHẨM ĐƯỢC THÊM VÀO GIỎ NHIỀU NHẤT';
PRINT '====================================================================';
SELECT TOP 10 p.ProductId, p.Name AS ProductName, c.Name AS CategoryName, COUNT(*) AS CartCount
FROM dbo.UserInteractions ui
JOIN dbo.Products p ON ui.ProductId = p.ProductId
JOIN dbo.Categories c ON p.CategoryId = c.CategoryId
WHERE ui.InteractionType = 2
GROUP BY p.ProductId, p.Name, c.Name
ORDER BY CartCount DESC;

PRINT '====================================================================';
PRINT '7. TOP 10 SẢN PHẨM ĐƯỢC MUA NHIỀU NHẤT';
PRINT '====================================================================';
SELECT TOP 10 p.ProductId, p.Name AS ProductName, c.Name AS CategoryName, COUNT(*) AS PurchaseCount
FROM dbo.UserInteractions ui
JOIN dbo.Products p ON ui.ProductId = p.ProductId
JOIN dbo.Categories c ON p.CategoryId = c.CategoryId
WHERE ui.InteractionType = 3
GROUP BY p.ProductId, p.Name, c.Name
ORDER BY PurchaseCount DESC;

PRINT '====================================================================';
PRINT '8. TOP 10 USER CÓ NHIỀU TƯƠNG TÁC NHẤT';
PRINT '====================================================================';
SELECT TOP 10 u.UserId, u.Username, u.FullName, COUNT(*) AS TotalInteractions,
       COUNT(DISTINCT ui.ProductId) AS UniqueProductsInteracted
FROM dbo.UserInteractions ui
JOIN dbo.Users u ON ui.UserId = u.UserId
GROUP BY u.UserId, u.Username, u.FullName
ORDER BY TotalInteractions DESC;

PRINT '====================================================================';
PRINT '9. KIỂM TRA FOREIGN KEY & RÁC DỮ LIỆU (ORPHAN RECORDS)';
PRINT '====================================================================';
SELECT 'Orphan OrderDetails -> Orders' AS CheckType, COUNT(*) AS InvalidCount
FROM dbo.OrderDetails od LEFT JOIN dbo.Orders o ON od.OrderId = o.OrderId WHERE o.OrderId IS NULL
UNION ALL
SELECT 'Orphan OrderDetails -> Products', COUNT(*)
FROM dbo.OrderDetails od LEFT JOIN dbo.Products p ON od.ProductId = p.ProductId WHERE p.ProductId IS NULL
UNION ALL
SELECT 'Orphan UserInteractions -> Users', COUNT(*)
FROM dbo.UserInteractions ui LEFT JOIN dbo.Users u ON ui.UserId = u.UserId WHERE u.UserId IS NULL
UNION ALL
SELECT 'Orphan UserInteractions -> Products', COUNT(*)
FROM dbo.UserInteractions ui LEFT JOIN dbo.Products p ON ui.ProductId = p.ProductId WHERE p.ProductId IS NULL;

PRINT '====================================================================';
PRINT '10. KIỂM TRA DỮ LIỆU NULL BẤT HỢP LÝ VÀ ĐIỀU KIỆN RÀNG BUỘC';
PRINT '====================================================================';
SELECT 'Products Invalid Price' AS CheckType, COUNT(*) AS ViolationCount FROM dbo.Products WHERE Price <= 0
UNION ALL
SELECT 'Products Invalid Stock', COUNT(*) FROM dbo.Products WHERE Stock < 0
UNION ALL
SELECT 'OrderDetails Invalid Quantity', COUNT(*) FROM dbo.OrderDetails WHERE Quantity <= 0
UNION ALL
SELECT 'Ratings Invalid Score', COUNT(*) FROM dbo.Ratings WHERE RatingValue < 1 OR RatingValue > 5;

PRINT '====================================================================';
PRINT '11. KIỂM TRA SỰ KHỚP DỮ LIỆU GIỮA PURCHASE INTERACTIONS VÀ ORDERS/ORDERDETAILS';
PRINT '====================================================================';
SELECT 
    (SELECT COUNT(*) FROM dbo.UserInteractions WHERE InteractionType = 3) AS TotalPurchaseInteractions,
    (SELECT COUNT(DISTINCT CAST(o.UserId AS VARCHAR) + '_' + CAST(od.ProductId AS VARCHAR)) 
     FROM dbo.Orders o JOIN dbo.OrderDetails od ON o.OrderId = od.OrderId 
     WHERE o.Status IN (N'Completed', N'Shipping', N'Confirmed')) AS ValidUserProductPurchasePairs;
GO
