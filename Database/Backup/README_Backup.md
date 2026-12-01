# BACKUP DATABASE — NGÀY 02/11/2026

## 1. Danh sách backup

| Thời điểm | File | Kích thước | Trạng thái dữ liệu |
|---|---|---:|---|
| Trước khi sửa | `C:\Program Files\Microsoft SQL Server\MSSQL16.MSSQLSERVER\MSSQL\Backup\SmartEcommerceDb_20261102_before_fix.bak` | 10,5 MB | 7.311 interactions, `Ratings` rỗng, chưa có Type 4 |
| Sau khi seed Ratings | `E:\Ứng dụng kết hợp Kepler và Coati\Database\Backup\SmartEcommerceDb_20261102_sau_khi_seed_ratings.bak` | 1,5 MB (nén) | 7.775 interactions, 464 Ratings, có Type 4 |

> File trong thư mục `Program Files` cần quyền Administrator mới mở/copy được.

## 2. Cách khôi phục bản "trước khi sửa"

> ⚠️ Chỉ làm khi thật sự cần quay lại trạng thái cũ. Thao tác này **ghi đè toàn bộ** database hiện tại.

Mở SSMS → New Query → chạy:

```sql
USE master;
GO

ALTER DATABASE SmartEcommerceDb
SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
GO

RESTORE DATABASE SmartEcommerceDb
FROM DISK = N'C:\Program Files\Microsoft SQL Server\MSSQL16.MSSQLSERVER\MSSQL\Backup\SmartEcommerceDb_20261102_before_fix.bak'
WITH REPLACE, RECOVERY;
GO

ALTER DATABASE SmartEcommerceDb
SET MULTI_USER;
GO
```

## 3. Cách kiểm tra file backup có hỏng hay không (không ghi đè)

```sql
RESTORE VERIFYONLY
FROM DISK = N'C:\Program Files\Microsoft SQL Server\MSSQL16.MSSQLSERVER\MSSQL\Backup\SmartEcommerceDb_20261102_before_fix.bak'
WITH CHECKSUM;
```

Kết quả mong đợi: `The backup set on file 1 is valid.`

## 4. Lưu ý

- Bản backup **không bao gồm code**. Code trước khi sửa nằm ở bản dự án `C:\Ứng dụng kết hợp Kepler và Coati` (bản backup).
- Bản đang dùng để phát triển là `E:\Ứng dụng kết hợp Kepler và Coati`.
