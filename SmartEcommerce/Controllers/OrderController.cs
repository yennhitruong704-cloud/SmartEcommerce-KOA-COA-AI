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
    public class OrderController : Controller
    {
        private readonly ApplicationDbContext _context;
        private readonly IInteractionService _interactionService;
        private readonly IMemoryCache _cache;

        public OrderController(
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
            var orders = await _context.Orders
                .Include(o => o.OrderDetails)
                .ThenInclude(od => od.Product)
                .Where(o => o.UserId == userId)
                .OrderByDescending(o => o.OrderDate)
                .ToListAsync();

            return View(orders);
        }

        public async Task<IActionResult> Details(int id)
        {
            int userId = GetCurrentUserId();
            var order = await _context.Orders
                .Include(o => o.OrderDetails)
                .ThenInclude(od => od.Product)
                .FirstOrDefaultAsync(o => o.OrderId == id && (o.UserId == userId || User.IsInRole("Admin")));

            if (order == null)
            {
                return NotFound();
            }

            return View(order);
        }

        [HttpGet]
        public async Task<IActionResult> Checkout()
        {
            int userId = GetCurrentUserId();
            var cart = await _context.Carts
                .Include(c => c.CartItems)
                .ThenInclude(ci => ci.Product)
                .FirstOrDefaultAsync(c => c.UserId == userId);

            if (cart == null || !cart.CartItems.Any())
            {
                TempData["ErrorMessage"] = "Giỏ hàng của bạn đang trống.";
                return RedirectToAction("Index", "Cart");
            }

            var user = await _context.Users.FindAsync(userId);
            ViewBag.User = user;

            return View(cart);
        }

        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> PlaceOrder(string shippingAddress, string paymentMethod = "COD")
        {
            int userId = GetCurrentUserId();
            if (userId <= 0)
            {
                return RedirectToAction("Login", "Account");
            }

            var cart = await _context.Carts
                .Include(c => c.CartItems)
                .ThenInclude(ci => ci.Product)
                .FirstOrDefaultAsync(c => c.UserId == userId);

            if (cart == null || cart.CartItems == null || !cart.CartItems.Any())
            {
                TempData["ErrorMessage"] = "Giỏ hàng của bạn đang trống.";
                return RedirectToAction("Index", "Cart");
            }

            // Kiểm tra tồn kho (Stock) của tất cả sản phẩm trước khi tạo đơn hàng
            foreach (var item in cart.CartItems)
            {
                if (item.Product == null || !item.Product.IsActive)
                {
                    TempData["ErrorMessage"] = "Trong giỏ hàng có sản phẩm không tồn tại hoặc đã ngừng kinh doanh.";
                    return RedirectToAction("Index", "Cart");
                }

                if (item.Product.Stock < item.Quantity)
                {
                    if (item.Product.Stock <= 0)
                    {
                        TempData["ErrorMessage"] = $"Sản phẩm '{item.Product.Name}' hiện đã hết hàng. Vui lòng xóa khỏi giỏ hàng.";
                    }
                    else
                    {
                        TempData["ErrorMessage"] = $"Sản phẩm '{item.Product.Name}' chỉ còn {item.Product.Stock} sản phẩm trong kho (bạn đang chọn {item.Quantity}).";
                    }
                    return RedirectToAction("Index", "Cart");
                }
            }

            if (string.IsNullOrWhiteSpace(shippingAddress))
            {
                shippingAddress = "Địa chỉ nhận hàng mặc định";
            }

            decimal totalAmount = cart.CartItems.Sum(ci => ci.Quantity * (ci.Product != null ? ci.Product.Price : 0));
            string orderStatus = paymentMethod == "BANK_TRANSFER" ? "Awaiting Transfer" : "Confirmed";

            using var transaction = await _context.Database.BeginTransactionAsync();
            try
            {
                var order = new Order
                {
                    UserId = userId,
                    OrderDate = DateTime.UtcNow,
                    TotalAmount = totalAmount,
                    Status = orderStatus,
                    ShippingAddress = $"{shippingAddress} (PTTT: {(paymentMethod == "BANK_TRANSFER" ? "Chuyển khoản Ngân hàng" : "COD")})",
                    CreatedAt = DateTime.UtcNow
                };

                _context.Orders.Add(order);
                await _context.SaveChangesAsync();

                foreach (var item in cart.CartItems)
                {
                    var product = item.Product!;

                    // 1. Tạo chi tiết đơn hàng
                    var orderDetail = new OrderDetail
                    {
                        OrderId = order.OrderId,
                        ProductId = item.ProductId,
                        Quantity = item.Quantity,
                        UnitPrice = product.Price
                    };
                    _context.OrderDetails.Add(orderDetail);

                    // 2. Trừ tồn kho
                    product.Stock -= item.Quantity;
                    product.UpdatedAt = DateTime.UtcNow;

                    // 3. Lưu tương tác "Purchase" (InteractionType = 3, Score = 5.0)
                    _context.UserInteractions.Add(new UserInteraction
                    {
                        UserId = userId,
                        ProductId = item.ProductId,
                        InteractionType = 3, // 3 = Purchase
                        InteractionScore = 5.0,
                        CreatedAt = DateTime.UtcNow
                    });
                }

                // 4. Xóa giỏ hàng & Lưu Database
                _context.CartItems.RemoveRange(cart.CartItems);
                await _context.SaveChangesAsync();

                await transaction.CommitAsync();

                // 5. Xóa cache gợi ý của user để cập nhật gợi ý mới ngay khi về Trang chủ
                _cache.Remove($"rec_user_{userId}");

                TempData["SuccessMessage"] = $"Đặt hàng thành công! Mã đơn hàng của bạn là #{order.OrderId}.";
                return RedirectToAction("Details", new { id = order.OrderId });
            }
            catch (Exception ex)
            {
                await transaction.RollbackAsync();
                TempData["ErrorMessage"] = $"Có lỗi xảy ra trong quá trình xử lý đơn hàng: {ex.Message}";
                return RedirectToAction("Index", "Cart");
            }
        }

        // =====================================================================
        // CHỨC NĂNG HỦY ĐƠN HÀNG KÈM LÝ DO HỦY & HOÀN LẠI TỒN KHO (STOCK)
        // =====================================================================
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> CancelOrder(int orderId, string cancelReason, string? otherReason)
        {
            int userId = GetCurrentUserId();
            var order = await _context.Orders
                .Include(o => o.OrderDetails)
                .ThenInclude(od => od.Product)
                .FirstOrDefaultAsync(o => o.OrderId == orderId && (o.UserId == userId || User.IsInRole("Admin")));

            if (order == null)
            {
                TempData["ErrorMessage"] = "Không tìm thấy đơn hàng.";
                return RedirectToAction("Index");
            }

            if (order.Status == "Cancelled" || order.Status == "Returned")
            {
                TempData["ErrorMessage"] = "Đơn hàng này đã được hủy hoặc hoàn trả trước đó.";
                return RedirectToAction("Details", new { id = orderId });
            }

            if (order.Status == "Completed" && !User.IsInRole("Admin"))
            {
                TempData["ErrorMessage"] = "Đơn hàng đã giao thành công không thể hủy. Bạn vui lòng sử dụng chức năng 'Yêu cầu Hoàn hàng / Trả hàng'.";
                return RedirectToAction("Details", new { id = orderId });
            }

            string finalReason = cancelReason == "Other" && !string.IsNullOrWhiteSpace(otherReason)
                ? otherReason.Trim()
                : cancelReason;

            if (string.IsNullOrWhiteSpace(finalReason))
            {
                finalReason = "Khách hàng thay đổi nhu cầu mua sắm";
            }

            // Hoàn lại số lượng tồn kho (Stock) cho từng sản phẩm trong đơn hàng bị hủy
            foreach (var item in order.OrderDetails)
            {
                if (item.Product != null)
                {
                    item.Product.Stock += item.Quantity;
                    item.Product.UpdatedAt = DateTime.UtcNow;
                }
            }

            order.Status = "Cancelled";
            string note = $" | [Lý do hủy ({DateTime.Now:dd/MM HH:mm}): {finalReason}]";
            if ((order.ShippingAddress.Length + note.Length) <= 255)
            {
                order.ShippingAddress += note;
            }
            else
            {
                order.ShippingAddress = order.ShippingAddress.Substring(0, Math.Max(0, 255 - note.Length)) + note;
            }

            await _context.SaveChangesAsync();
            _cache.Remove($"rec_user_{userId}");

            TempData["SuccessMessage"] = $"Đã hủy đơn hàng #{orderId} thành công. Lý do: {finalReason} (Đã hoàn lại tồn kho).";
            return RedirectToAction("Details", new { id = orderId });
        }

        // =====================================================================
        // CHỨC NĂNG YÊU CẦU HOÀN HÀNG / ĐỔI TRẢ KÈM LÝ DO HOÀN HÀNG
        // =====================================================================
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> ReturnOrder(int orderId, string returnReason, string? returnNote)
        {
            int userId = GetCurrentUserId();
            var order = await _context.Orders
                .Include(o => o.OrderDetails)
                .ThenInclude(od => od.Product)
                .FirstOrDefaultAsync(o => o.OrderId == orderId && (o.UserId == userId || User.IsInRole("Admin")));

            if (order == null)
            {
                TempData["ErrorMessage"] = "Không tìm thấy đơn hàng.";
                return RedirectToAction("Index");
            }

            if (order.Status == "Cancelled" || order.Status == "Returned")
            {
                TempData["ErrorMessage"] = "Đơn hàng này đã ở trạng thái hủy hoặc hoàn hàng.";
                return RedirectToAction("Details", new { id = orderId });
            }

            string finalReason = !string.IsNullOrWhiteSpace(returnNote)
                ? $"{returnReason} ({returnNote.Trim()})"
                : returnReason;

            if (string.IsNullOrWhiteSpace(finalReason))
            {
                finalReason = "Sản phẩm lỗi kỹ thuật / Không đúng mô tả";
            }

            // Hoàn lại tồn kho khi khách hoàn trả hàng
            foreach (var item in order.OrderDetails)
            {
                if (item.Product != null)
                {
                    item.Product.Stock += item.Quantity;
                    item.Product.UpdatedAt = DateTime.UtcNow;
                }
            }

            order.Status = "Returned";
            string note = $" | [Lý do hoàn hàng ({DateTime.Now:dd/MM HH:mm}): {finalReason}]";
            if ((order.ShippingAddress.Length + note.Length) <= 255)
            {
                order.ShippingAddress += note;
            }
            else
            {
                order.ShippingAddress = order.ShippingAddress.Substring(0, Math.Max(0, 255 - note.Length)) + note;
            }

            await _context.SaveChangesAsync();
            _cache.Remove($"rec_user_{userId}");

            TempData["SuccessMessage"] = $"Đã ghi nhận yêu cầu hoàn trả đơn hàng #{orderId}. Lý do: {finalReason}.";
            return RedirectToAction("Details", new { id = orderId });
        }
    }
}
