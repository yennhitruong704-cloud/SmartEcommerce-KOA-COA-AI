using Microsoft.EntityFrameworkCore;
using SmartEcommerce.Models;

namespace SmartEcommerce.Data
{
    public class ApplicationDbContext : DbContext
    {
        public ApplicationDbContext(DbContextOptions<ApplicationDbContext> options)
            : base(options)
        {
        }

        public DbSet<User> Users { get; set; } = null!;
        public DbSet<Category> Categories { get; set; } = null!;
        public DbSet<Product> Products { get; set; } = null!;
        public DbSet<Cart> Carts { get; set; } = null!;
        public DbSet<CartItem> CartItems { get; set; } = null!;
        public DbSet<Order> Orders { get; set; } = null!;
        public DbSet<OrderDetail> OrderDetails { get; set; } = null!;
        public DbSet<Rating> Ratings { get; set; } = null!;
        public DbSet<UserInteraction> UserInteractions { get; set; } = null!;

        protected override void OnModelCreating(ModelBuilder modelBuilder)
        {
            base.OnModelCreating(modelBuilder);

            // =========================================================================
            // UNIQUE CONSTRAINTS
            // =========================================================================
            modelBuilder.Entity<User>()
                .HasIndex(u => u.Username)
                .IsUnique();

            modelBuilder.Entity<User>()
                .HasIndex(u => u.Email)
                .IsUnique();

            modelBuilder.Entity<Category>()
                .HasIndex(c => c.Name)
                .IsUnique();

            modelBuilder.Entity<Cart>()
                .HasIndex(c => c.UserId)
                .IsUnique();

            modelBuilder.Entity<CartItem>()
                .HasIndex(ci => new { ci.CartId, ci.ProductId })
                .IsUnique();

            modelBuilder.Entity<Rating>()
                .HasIndex(r => new { r.UserId, r.ProductId })
                .IsUnique();

            // =========================================================================
            // RELATIONSHIPS & CASCADE BEHAVIORS
            // =========================================================================
            
            // Category 1 - N Product
            modelBuilder.Entity<Product>()
                .HasOne(p => p.Category)
                .WithMany(c => c.Products)
                .HasForeignKey(p => p.CategoryId)
                .OnDelete(DeleteBehavior.Cascade);

            // User 1 - 1 Cart
            modelBuilder.Entity<Cart>()
                .HasOne(c => c.User)
                .WithOne(u => u.Cart)
                .HasForeignKey<Cart>(c => c.UserId)
                .OnDelete(DeleteBehavior.Cascade);

            // Cart 1 - N CartItem
            modelBuilder.Entity<CartItem>()
                .HasOne(ci => ci.Cart)
                .WithMany(c => c.CartItems)
                .HasForeignKey(ci => ci.CartId)
                .OnDelete(DeleteBehavior.Cascade);

            modelBuilder.Entity<CartItem>()
                .HasOne(ci => ci.Product)
                .WithMany(p => p.CartItems)
                .HasForeignKey(ci => ci.ProductId)
                .OnDelete(DeleteBehavior.Cascade);

            // User 1 - N Order
            modelBuilder.Entity<Order>()
                .HasOne(o => o.User)
                .WithMany(u => u.Orders)
                .HasForeignKey(o => o.UserId)
                .OnDelete(DeleteBehavior.Restrict);

            // Order 1 - N OrderDetail
            modelBuilder.Entity<OrderDetail>()
                .HasOne(od => od.Order)
                .WithMany(o => o.OrderDetails)
                .HasForeignKey(od => od.OrderId)
                .OnDelete(DeleteBehavior.Cascade);

            modelBuilder.Entity<OrderDetail>()
                .HasOne(od => od.Product)
                .WithMany(p => p.OrderDetails)
                .HasForeignKey(od => od.ProductId)
                .OnDelete(DeleteBehavior.Restrict);

            // User 1 - N Rating / Product 1 - N Rating
            modelBuilder.Entity<Rating>()
                .HasOne(r => r.User)
                .WithMany(u => u.Ratings)
                .HasForeignKey(r => r.UserId)
                .OnDelete(DeleteBehavior.Cascade);

            modelBuilder.Entity<Rating>()
                .HasOne(r => r.Product)
                .WithMany(p => p.Ratings)
                .HasForeignKey(r => r.ProductId)
                .OnDelete(DeleteBehavior.Cascade);

            // User 1 - N UserInteraction / Product 1 - N UserInteraction
            modelBuilder.Entity<UserInteraction>()
                .HasOne(ui => ui.User)
                .WithMany(u => u.UserInteractions)
                .HasForeignKey(ui => ui.UserId)
                .OnDelete(DeleteBehavior.Cascade);

            modelBuilder.Entity<UserInteraction>()
                .HasOne(ui => ui.Product)
                .WithMany(p => p.UserInteractions)
                .HasForeignKey(ui => ui.ProductId)
                .OnDelete(DeleteBehavior.Cascade);

            // =========================================================================
            // INDEXES FOR AI & QUERY OPTIMIZATION
            // =========================================================================
            modelBuilder.Entity<Product>()
                .HasIndex(p => p.CategoryId);

            modelBuilder.Entity<Order>()
                .HasIndex(o => o.UserId);

            modelBuilder.Entity<OrderDetail>()
                .HasIndex(od => od.OrderId);

            modelBuilder.Entity<OrderDetail>()
                .HasIndex(od => od.ProductId);

            modelBuilder.Entity<UserInteraction>()
                .HasIndex(ui => ui.UserId);

            modelBuilder.Entity<UserInteraction>()
                .HasIndex(ui => ui.ProductId);

            modelBuilder.Entity<UserInteraction>()
                .HasIndex(ui => new { ui.UserId, ui.ProductId });

            modelBuilder.Entity<UserInteraction>()
                .HasIndex(ui => ui.CreatedAt);

            // =========================================================================
            // COMPUTED COLUMN
            // =========================================================================
            modelBuilder.Entity<OrderDetail>()
                .Property(od => od.Subtotal)
                .HasComputedColumnSql("[Quantity] * [UnitPrice]", stored: true);
        }
    }
}
