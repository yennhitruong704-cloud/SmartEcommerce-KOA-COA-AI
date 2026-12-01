/* ============================================================================
   KIEM TRA DU LIEU PHUC VU DO AN - NGAY 02/11/2026
   Database : SmartEcommerceDb
   Muc dich : Chi DOC du lieu (SELECT), KHONG sua/xoa bat ky ban ghi nao.
   Cach dung: Mo SSMS -> ket noi localhost (Windows Authentication)
              -> File > Open > File... -> chon file nay -> bam F5
   ============================================================================ */

USE SmartEcommerceDb;
GO

/* ---------------------------------------------------------------------------
   1. TONG QUAN: so dong tung bang
   --------------------------------------------------------------------------- */
PRINT N'=== 1. SO DONG TUNG BANG ===';
SELECT t.name AS TableName, SUM(p.rows) AS RowCounts
FROM sys.tables t
JOIN sys.partitions p ON t.object_id = p.object_id AND p.index_id IN (0,1)
GROUP BY t.name
ORDER BY t.name;
GO

/* ---------------------------------------------------------------------------
   2. THONG KE THEO LOAI TUONG TAC
   --------------------------------------------------------------------------- */
PRINT N'=== 2. THONG KE InteractionType ===';
SELECT InteractionType,
       COUNT(*)                  AS SoLuong,
       COUNT(DISTINCT UserId)    AS SoUser,
       COUNT(DISTINCT ProductId) AS SoSanPham,
       MIN(CreatedAt)            AS TuNgay,
       MAX(CreatedAt)            AS DenNgay
FROM UserInteractions
GROUP BY InteractionType
ORDER BY InteractionType;
GO

/* ---------------------------------------------------------------------------
   3. KIEM TRA NULL
   --------------------------------------------------------------------------- */
PRINT N'=== 3. KIEM TRA NULL ===';
SELECT COUNT(*) AS TongBanGhi,
       SUM(CASE WHEN UserId           IS NULL THEN 1 ELSE 0 END) AS NullUserId,
       SUM(CASE WHEN ProductId        IS NULL THEN 1 ELSE 0 END) AS NullProductId,
       SUM(CASE WHEN InteractionType  IS NULL THEN 1 ELSE 0 END) AS NullInteractionType,
       SUM(CASE WHEN InteractionScore IS NULL THEN 1 ELSE 0 END) AS NullInteractionScore,
       SUM(CASE WHEN CreatedAt        IS NULL THEN 1 ELSE 0 END) AS NullCreatedAt
FROM UserInteractions;
GO

/* ---------------------------------------------------------------------------
   4. KIEM TRA TRUNG LAP
   --------------------------------------------------------------------------- */
PRINT N'=== 4.1 TONG DONG vs CAP PHAN BIET ===';
SELECT COUNT(*) AS TongDong,
       COUNT(DISTINCT CONCAT(UserId,'-',ProductId,'-',InteractionType)) AS SoCapPhanBiet,
       COUNT(*) - COUNT(DISTINCT CONCAT(UserId,'-',ProductId,'-',InteractionType)) AS SoDongDuThua
FROM UserInteractions;
GO

PRINT N'=== 4.2 TOP 10 CAP LAP NHIEU NHAT ===';
SELECT TOP 10 UserId, ProductId, InteractionType, COUNT(*) AS SoLan
FROM UserInteractions
GROUP BY UserId, ProductId, InteractionType
HAVING COUNT(*) > 1
ORDER BY SoLan DESC;
GO

PRINT N'=== 4.3 TRUNG TUYET DOI (5 cot giong het) ===';
SELECT COUNT(*) AS SoNhomTrungTuyetDoi
FROM (
    SELECT UserId, ProductId, InteractionType, InteractionScore, CreatedAt
    FROM UserInteractions
    GROUP BY UserId, ProductId, InteractionType, InteractionScore, CreatedAt
    HAVING COUNT(*) > 1
) x;
GO

/* ---------------------------------------------------------------------------
   5. PHAN BO DIEM SO THEO LOAI
   --------------------------------------------------------------------------- */
PRINT N'=== 5. PHAN BO InteractionScore ===';
SELECT InteractionType,
       COUNT(*) AS SoDong,
       MIN(InteractionScore) AS MinScore,
       AVG(InteractionScore) AS AvgScore,
       MAX(InteractionScore) AS MaxScore,
       COUNT(DISTINCT InteractionScore) AS SoGiaTriKhacNhau
FROM UserInteractions
GROUP BY InteractionType
ORDER BY InteractionType;
GO

/* ---------------------------------------------------------------------------
   6. PHAN BO THEO USER / SAN PHAM
   --------------------------------------------------------------------------- */
PRINT N'=== 6.1 PHAN BO THEO USER ===';
SELECT COUNT(*) AS SoUserCoTuongTac,
       MIN(SoTuongTac) AS Min, AVG(SoTuongTac) AS Avg, MAX(SoTuongTac) AS Max,
       SUM(CASE WHEN SoTuongTac = 1 THEN 1 ELSE 0 END) AS UserChiCo1TuongTac,
       SUM(CASE WHEN SoTuongTac < 5 THEN 1 ELSE 0 END) AS UserDuoi5TuongTac
FROM (SELECT UserId, COUNT(*) AS SoTuongTac FROM UserInteractions GROUP BY UserId) u;
GO

PRINT N'=== 6.2 PHAN BO THEO SAN PHAM ===';
SELECT COUNT(*) AS SoSanPhamCoTuongTac,
       MIN(SoTuongTac) AS Min, AVG(SoTuongTac) AS Avg, MAX(SoTuongTac) AS Max,
       SUM(CASE WHEN SoTuongTac = 1 THEN 1 ELSE 0 END) AS SanPhamChiCo1TuongTac
FROM (SELECT ProductId, COUNT(*) AS SoTuongTac FROM UserInteractions GROUP BY ProductId) p;
GO

PRINT N'=== 6.3 USER / SAN PHAM KHONG CO TUONG TAC ===';
SELECT u.UserId, u.Username, u.Role
FROM Users u
WHERE NOT EXISTS (SELECT 1 FROM UserInteractions i WHERE i.UserId = u.UserId);
GO

/* ---------------------------------------------------------------------------
   7. DO DAC MA TRAN SAU KHI GOP (User x Product)
   --------------------------------------------------------------------------- */
PRINT N'=== 7. DO DAC MA TRAN ===';
SELECT COUNT(*) AS SoCapUserProduct,
       CAST(COUNT(*) * 100.0 / ((SELECT COUNT(*) FROM Users) * (SELECT COUNT(*) FROM Products)) AS DECIMAL(6,2)) AS PhanTramO_Khac0,
       (SELECT COUNT(*) FROM Users) * (SELECT COUNT(*) FROM Products) AS TongSoO
FROM (SELECT DISTINCT UserId, ProductId FROM UserInteractions) x;
GO

/* ---------------------------------------------------------------------------
   8. PHAN BO THEO THANG (kiem tra chia train/test theo thoi gian)
   --------------------------------------------------------------------------- */
PRINT N'=== 8. PHAN BO THEO THANG ===';
SELECT FORMAT(CreatedAt, 'yyyy-MM') AS Thang,
       COUNT(*) AS SoSuKien,
       COUNT(DISTINCT UserId) AS SoUser
FROM UserInteractions
GROUP BY FORMAT(CreatedAt, 'yyyy-MM')
ORDER BY Thang;
GO

/* ---------------------------------------------------------------------------
   9. KIEM TRA ORPHAN (ban ghi mo coi)
   --------------------------------------------------------------------------- */
PRINT N'=== 9. KIEM TRA ORPHAN ===';
SELECT (SELECT COUNT(*) FROM UserInteractions i
        WHERE NOT EXISTS (SELECT 1 FROM Users u WHERE u.UserId = i.UserId)) AS OrphanUser,
       (SELECT COUNT(*) FROM UserInteractions i
        WHERE NOT EXISTS (SELECT 1 FROM Products p WHERE p.ProductId = i.ProductId)) AS OrphanProduct;
GO

/* ---------------------------------------------------------------------------
   10. TRANG THAI DON HANG & RATINGS
   --------------------------------------------------------------------------- */
PRINT N'=== 10. TRANG THAI DON HANG / RATINGS ===';
SELECT Status, COUNT(*) AS SoDon FROM Orders GROUP BY Status ORDER BY SoDon DESC;
SELECT COUNT(*) AS SoRating FROM Ratings;
SELECT COUNT(*) AS SoInteractionType4 FROM UserInteractions WHERE InteractionType = 4;
GO

PRINT N'=== HOAN TAT KIEM TRA ===';
GO
