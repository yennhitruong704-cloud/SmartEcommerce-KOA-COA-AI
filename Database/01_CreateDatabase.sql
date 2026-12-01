-- ============================================================================
-- PROJECT: E-Commerce Product Recommendation System (KOA + COA + CF)
-- SCRIPT 01: DATABASE CREATION & SCHEMA DEFINITION (SQL SERVER)
-- ============================================================================

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'SmartEcommerceDb')
BEGIN
    CREATE DATABASE SmartEcommerceDb;
END
GO

USE SmartEcommerceDb;
GO

-- 1. CLEANUP / DROP TABLES IF EXISTS (IN REVERSE DEPENDENCY ORDER)
IF OBJECT_ID('dbo.UserInteractions', 'U') IS NOT NULL DROP TABLE dbo.UserInteractions;
IF OBJECT_ID('dbo.Ratings', 'U') IS NOT NULL DROP TABLE dbo.Ratings;
IF OBJECT_ID('dbo.OrderDetails', 'U') IS NOT NULL DROP TABLE dbo.OrderDetails;
IF OBJECT_ID('dbo.Orders', 'U') IS NOT NULL DROP TABLE dbo.Orders;
IF OBJECT_ID('dbo.CartItems', 'U') IS NOT NULL DROP TABLE dbo.CartItems;
IF OBJECT_ID('dbo.Carts', 'U') IS NOT NULL DROP TABLE dbo.Carts;
IF OBJECT_ID('dbo.Products', 'U') IS NOT NULL DROP TABLE dbo.Products;
IF OBJECT_ID('dbo.Categories', 'U') IS NOT NULL DROP TABLE dbo.Categories;
IF OBJECT_ID('dbo.Users', 'U') IS NOT NULL DROP TABLE dbo.Users;
GO

-- 2. CREATE USERS TABLE
CREATE TABLE dbo.Users (
    UserId INT IDENTITY(1,1) NOT NULL,
    Username NVARCHAR(50) NOT NULL,
    PasswordHash NVARCHAR(255) NOT NULL,
    FullName NVARCHAR(100) NOT NULL,
    Email NVARCHAR(100) NOT NULL,
    PhoneNumber NVARCHAR(20) NULL,
    Address NVARCHAR(255) NULL,
    Role NVARCHAR(20) NOT NULL CONSTRAINT DF_Users_Role DEFAULT 'Customer',
    IsActive BIT NOT NULL CONSTRAINT DF_Users_IsActive DEFAULT 1,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Users_CreatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_Users PRIMARY KEY CLUSTERED (UserId ASC),
    CONSTRAINT UQ_Users_Username UNIQUE (Username),
    CONSTRAINT UQ_Users_Email UNIQUE (Email),
    CONSTRAINT CK_Users_Role CHECK (Role IN ('Customer', 'Admin'))
);
GO

-- 3. CREATE CATEGORIES TABLE
CREATE TABLE dbo.Categories (
    CategoryId INT IDENTITY(1,1) NOT NULL,
    Name NVARCHAR(100) NOT NULL,
    Description NVARCHAR(500) NULL,
    IsActive BIT NOT NULL CONSTRAINT DF_Categories_IsActive DEFAULT 1,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Categories_CreatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_Categories PRIMARY KEY CLUSTERED (CategoryId ASC),
    CONSTRAINT UQ_Categories_Name UNIQUE (Name)
);
GO

-- 4. CREATE PRODUCTS TABLE
CREATE TABLE dbo.Products (
    ProductId INT IDENTITY(1,1) NOT NULL,
    CategoryId INT NOT NULL,
    Name NVARCHAR(200) NOT NULL,
    Price DECIMAL(18, 2) NOT NULL,
    Description NVARCHAR(MAX) NULL,
    ImageUrl NVARCHAR(500) NULL,
    Stock INT NOT NULL CONSTRAINT DF_Products_Stock DEFAULT 0,
    IsActive BIT NOT NULL CONSTRAINT DF_Products_IsActive DEFAULT 1,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Products_CreatedAt DEFAULT SYSDATETIME(),
    UpdatedAt DATETIME2 NOT NULL CONSTRAINT DF_Products_UpdatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_Products PRIMARY KEY CLUSTERED (ProductId ASC),
    CONSTRAINT FK_Products_Categories FOREIGN KEY (CategoryId) REFERENCES dbo.Categories(CategoryId) ON DELETE CASCADE,
    CONSTRAINT CK_Products_Price CHECK (Price > 0),
    CONSTRAINT CK_Products_Stock CHECK (Stock >= 0)
);
GO

-- 5. CREATE CARTS TABLE
CREATE TABLE dbo.Carts (
    CartId INT IDENTITY(1,1) NOT NULL,
    UserId INT NOT NULL,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Carts_CreatedAt DEFAULT SYSDATETIME(),
    UpdatedAt DATETIME2 NOT NULL CONSTRAINT DF_Carts_UpdatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_Carts PRIMARY KEY CLUSTERED (CartId ASC),
    CONSTRAINT FK_Carts_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId) ON DELETE CASCADE,
    CONSTRAINT UQ_Carts_UserId UNIQUE (UserId)
);
GO

-- 6. CREATE CARTITEMS TABLE
CREATE TABLE dbo.CartItems (
    CartItemId INT IDENTITY(1,1) NOT NULL,
    CartId INT NOT NULL,
    ProductId INT NOT NULL,
    Quantity INT NOT NULL CONSTRAINT DF_CartItems_Quantity DEFAULT 1,
    AddedAt DATETIME2 NOT NULL CONSTRAINT DF_CartItems_AddedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_CartItems PRIMARY KEY CLUSTERED (CartItemId ASC),
    CONSTRAINT FK_CartItems_Carts FOREIGN KEY (CartId) REFERENCES dbo.Carts(CartId) ON DELETE CASCADE,
    CONSTRAINT FK_CartItems_Products FOREIGN KEY (ProductId) REFERENCES dbo.Products(ProductId) ON DELETE CASCADE,
    CONSTRAINT UQ_CartItems_CartProduct UNIQUE (CartId, ProductId),
    CONSTRAINT CK_CartItems_Quantity CHECK (Quantity > 0)
);
GO

-- 7. CREATE ORDERS TABLE
CREATE TABLE dbo.Orders (
    OrderId INT IDENTITY(1,1) NOT NULL,
    UserId INT NOT NULL,
    OrderDate DATETIME2 NOT NULL CONSTRAINT DF_Orders_OrderDate DEFAULT SYSDATETIME(),
    TotalAmount DECIMAL(18, 2) NOT NULL,
    Status NVARCHAR(20) NOT NULL CONSTRAINT DF_Orders_Status DEFAULT 'Pending',
    ShippingAddress NVARCHAR(255) NOT NULL,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Orders_CreatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_Orders PRIMARY KEY CLUSTERED (OrderId ASC),
    CONSTRAINT FK_Orders_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId),
    CONSTRAINT CK_Orders_TotalAmount CHECK (TotalAmount >= 0),
    CONSTRAINT CK_Orders_Status CHECK (Status IN ('Pending', 'Confirmed', 'Shipping', 'Completed', 'Cancelled'))
);
GO

-- 8. CREATE ORDERDETAILS TABLE
CREATE TABLE dbo.OrderDetails (
    OrderDetailId INT IDENTITY(1,1) NOT NULL,
    OrderId INT NOT NULL,
    ProductId INT NOT NULL,
    Quantity INT NOT NULL,
    UnitPrice DECIMAL(18, 2) NOT NULL,
    Subtotal AS (Quantity * UnitPrice) PERSISTED,
    
    CONSTRAINT PK_OrderDetails PRIMARY KEY CLUSTERED (OrderDetailId ASC),
    CONSTRAINT FK_OrderDetails_Orders FOREIGN KEY (OrderId) REFERENCES dbo.Orders(OrderId) ON DELETE CASCADE,
    CONSTRAINT FK_OrderDetails_Products FOREIGN KEY (ProductId) REFERENCES dbo.Products(ProductId),
    CONSTRAINT CK_OrderDetails_Quantity CHECK (Quantity > 0),
    CONSTRAINT CK_OrderDetails_UnitPrice CHECK (UnitPrice > 0)
);
GO

-- 9. CREATE RATINGS TABLE
CREATE TABLE dbo.Ratings (
    RatingId INT IDENTITY(1,1) NOT NULL,
    UserId INT NOT NULL,
    ProductId INT NOT NULL,
    RatingValue INT NOT NULL,
    Review NVARCHAR(1000) NULL,
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Ratings_CreatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_Ratings PRIMARY KEY CLUSTERED (RatingId ASC),
    CONSTRAINT FK_Ratings_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId) ON DELETE CASCADE,
    CONSTRAINT FK_Ratings_Products FOREIGN KEY (ProductId) REFERENCES dbo.Products(ProductId) ON DELETE CASCADE,
    CONSTRAINT UQ_Ratings_UserProduct UNIQUE (UserId, ProductId),
    CONSTRAINT CK_Ratings_RatingValue CHECK (RatingValue BETWEEN 1 AND 5)
);
GO

-- 10. CREATE USERINTERACTIONS TABLE (AI CORE TABLE)
CREATE TABLE dbo.UserInteractions (
    InteractionId BIGINT IDENTITY(1,1) NOT NULL,
    UserId INT NOT NULL,
    ProductId INT NOT NULL,
    InteractionType INT NOT NULL, -- 1: View, 2: Cart, 3: Purchase, 4: Rating
    InteractionScore FLOAT NOT NULL, -- Baseline score (View=1.0, Cart=3.0, Purchase=5.0, Rating=1.0-5.0)
    CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_UserInteractions_CreatedAt DEFAULT SYSDATETIME(),
    
    CONSTRAINT PK_UserInteractions PRIMARY KEY CLUSTERED (InteractionId ASC),
    CONSTRAINT FK_UserInteractions_Users FOREIGN KEY (UserId) REFERENCES dbo.Users(UserId) ON DELETE CASCADE,
    CONSTRAINT FK_UserInteractions_Products FOREIGN KEY (ProductId) REFERENCES dbo.Products(ProductId) ON DELETE CASCADE,
    CONSTRAINT CK_UserInteractions_Type CHECK (InteractionType IN (1, 2, 3, 4)),
    CONSTRAINT CK_UserInteractions_Score CHECK (InteractionScore > 0)
);
GO

-- ============================================================================
-- INDEXES FOR PERFORMANCE & AI DATA EXTRACTION
-- ============================================================================
CREATE NONCLUSTERED INDEX IX_Products_CategoryId ON dbo.Products(CategoryId);
CREATE NONCLUSTERED INDEX IX_Orders_UserId ON dbo.Orders(UserId);
CREATE NONCLUSTERED INDEX IX_OrderDetails_OrderId ON dbo.OrderDetails(OrderId);
CREATE NONCLUSTERED INDEX IX_OrderDetails_ProductId ON dbo.OrderDetails(ProductId);
CREATE NONCLUSTERED INDEX IX_UserInteractions_UserId ON dbo.UserInteractions(UserId);
CREATE NONCLUSTERED INDEX IX_UserInteractions_ProductId ON dbo.UserInteractions(ProductId);
CREATE NONCLUSTERED INDEX IX_UserInteractions_UserId_ProductId ON dbo.UserInteractions(UserId, ProductId);
CREATE NONCLUSTERED INDEX IX_UserInteractions_CreatedAt ON dbo.UserInteractions(CreatedAt);
CREATE NONCLUSTERED INDEX IX_UserInteractions_Type ON dbo.UserInteractions(InteractionType);
GO

-- ============================================================================
-- HELPER VIEWS FOR AI DATA PIPELINE
-- ============================================================================

-- View 1: Raw interaction logs with entity details
IF OBJECT_ID('dbo.vw_UserProductInteractions', 'V') IS NOT NULL DROP VIEW dbo.vw_UserProductInteractions;
GO
CREATE VIEW dbo.vw_UserProductInteractions AS
SELECT 
    ui.InteractionId,
    ui.UserId,
    u.Username,
    ui.ProductId,
    p.Name AS ProductName,
    p.CategoryId,
    c.Name AS CategoryName,
    ui.InteractionType,
    CASE 
        WHEN ui.InteractionType = 1 THEN 'View'
        WHEN ui.InteractionType = 2 THEN 'Cart'
        WHEN ui.InteractionType = 3 THEN 'Purchase'
        WHEN ui.InteractionType = 4 THEN 'Rating'
    END AS InteractionTypeName,
    ui.InteractionScore,
    ui.CreatedAt
FROM dbo.UserInteractions ui
INNER JOIN dbo.Users u ON ui.UserId = u.UserId
INNER JOIN dbo.Products p ON ui.ProductId = p.ProductId
INNER JOIN dbo.Categories c ON p.CategoryId = c.CategoryId;
GO

-- View 2: Aggregated implicit score matrix feed
IF OBJECT_ID('dbo.vw_UserProductMatrix', 'V') IS NOT NULL DROP VIEW dbo.vw_UserProductMatrix;
GO
CREATE VIEW dbo.vw_UserProductMatrix AS
SELECT 
    UserId,
    ProductId,
    COUNT(CASE WHEN InteractionType = 1 THEN 1 END) AS ViewCount,
    COUNT(CASE WHEN InteractionType = 2 THEN 1 END) AS CartCount,
    COUNT(CASE WHEN InteractionType = 3 THEN 1 END) AS PurchaseCount,
    MAX(CASE WHEN InteractionType = 4 THEN InteractionScore END) AS LatestRating,
    SUM(InteractionScore) AS TotalBaselineScore,
    MAX(CreatedAt) AS LastInteractionAt
FROM dbo.UserInteractions
GROUP BY UserId, ProductId;
GO
