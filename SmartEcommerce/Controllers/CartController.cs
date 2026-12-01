using System;
using System.Linq;
using System.Security.Claims;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using SmartEcommerce.Data;
using SmartEcommerce.Models;
using SmartEcommerce.Services;

namespace SmartEcommerce.Controllers
{
    [Authorize]
    public class CartController : Controller
    {
        private readonly ApplicationDbContext _context;
        private readonly IInteractionService _interactionService;
        private readonly IMemoryCache _cache;

        public CartController(
            ApplicationDbContext context,
            IInteractionService interactionService,
            IMemoryCache cache)
        {
            _context = context;
            _interactionService = interactionService;
            _cache = cache;
        }

        private int GetCurrentUserId()
        {
            var userIdClaim = User.FindFirst(ClaimTypes.NameIdentifier);
            return userIdClaim != null && int.TryParse(userIdClaim.Value, out int uid) ? uid : 0;
        }

        public async Task<IActionResult> Index()
        {
            int userId = GetCurrentUserId();
            var cart = await _context.Carts
                .Include(c => c.CartItems)
                .ThenInclude(ci => ci.Product)
                .ThenInclude(p => p.Category)
                .FirstOrDefaultAsync(c => c.UserId == userId);

            if (cart == null)
            {
                cart = new Cart { UserId = userId, CreatedAt = DateTime.UtcNow, UpdatedAt = DateTime.UtcNow };
                _context.Carts.Add(cart);
                await _context.SaveChangesAsync();
            }

            return View(cart);
        }

        [HttpPost]
        public async Task<IActionResult> AddToCart(int productId, int quantity = 1)
        {
            int userId = GetCurrentUserId();
            if (userId <= 0)
            {
                return RedirectToAction("Login", "Account");
            }

            if (quantity <= 0) quantity = 1;

            var product = await _context.Products.FindAsync(productId);

            if (product == null || !product.IsActive)
            {
                TempData["ErrorMessage"] = "Sản phẩm không tồn tại hoặc đã ngừng kinh doanh.";
                return RedirectToAction("Index", "Product");
            }

            if (product.Stock < quantity)
            {
                TempData["ErrorMessage"] = $"Sản phẩm '{product.Name}' hiện chỉ còn {product.Stock} sản phẩm trong kho.";
                return RedirectToAction("Details", "Product", new { id = productId });
            }

            var cart = await _context.Carts
                .Include(c => c.CartItems)
                .FirstOrDefaultAsync(c => c.UserId == userId);

            if (cart == null)
            {
                cart = new Cart { UserId = userId, CreatedAt = DateTime.UtcNow, UpdatedAt = DateTime.UtcNow };
                _context.Carts.Add(cart);
                await _context.SaveChangesAsync();
            }

            var existingItem = cart.CartItems.FirstOrDefault(ci => ci.ProductId == productId);
            if (existingItem != null)
            {
                if (existingItem.Quantity + quantity > product.Stock)
                {
                    TempData["ErrorMessage"] = $"Số lượng trong giỏ vượt quá tồn kho hiện có ({product.Stock} sản phẩm).";
                    return RedirectToAction("Index");
                }
                existingItem.Quantity += quantity;
            }
            else
            {
                cart.CartItems.Add(new CartItem
                {
                    CartId = cart.CartId,
                    ProductId = productId,
                    Quantity = quantity,
                    AddedAt = DateTime.UtcNow
                });
            }

            cart.UpdatedAt = DateTime.UtcNow;
            await _context.SaveChangesAsync();

            // 1. Lưu tương tác "AddToCart" (InteractionType = 2, Score = 3.0)
            await _interactionService.LogInteractionAsync(
                userId: userId,
                productId: productId,
                interactionType: 2, // 2 = Cart ("AddToCart")
                baselineScore: 3.0
            );

            // 2. Xóa cache gợi ý của user để cập nhật danh sách gợi ý mới ngay khi về Trang chủ
            _cache.Remove($"rec_user_{userId}");

            TempData["SuccessMessage"] = $"Đã thêm '{product.Name}' vào giỏ hàng!";
            return RedirectToAction("Index");
        }

        [HttpPost]
        public async Task<IActionResult> UpdateQuantity(int cartItemId, int quantity)
        {
            var cartItem = await _context.CartItems
                .Include(ci => ci.Product)
                .FirstOrDefaultAsync(ci => ci.CartItemId == cartItemId);

            if (cartItem != null && quantity > 0)
            {
                if (cartItem.Product != null && quantity > cartItem.Product.Stock)
                {
                    TempData["ErrorMessage"] = $"Sản phẩm '{cartItem.Product.Name}' chỉ còn {cartItem.Product.Stock} sản phẩm trong kho.";
                    return RedirectToAction("Index");
                }

                cartItem.Quantity = quantity;
                await _context.SaveChangesAsync();
            }
            return RedirectToAction("Index");
        }

        [HttpPost]
        public async Task<IActionResult> RemoveItem(int cartItemId)
        {
            var cartItem = await _context.CartItems.FindAsync(cartItemId);
            if (cartItem != null)
            {
                _context.CartItems.Remove(cartItem);
                await _context.SaveChangesAsync();
            }
            return RedirectToAction("Index");
        }
    }
}
