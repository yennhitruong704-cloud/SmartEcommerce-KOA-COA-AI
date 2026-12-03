using System;
using System.Linq;
using System.Net.Http;
using System.Net.Http.Json;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartEcommerce.Data;
using SmartEcommerce.Models;

namespace SmartEcommerce.Controllers
{
    [Authorize(Roles = "Admin")]
    public class AdminController : Controller
    {
        private readonly ApplicationDbContext _context;
        private readonly HttpClient _httpClient;
        private readonly string _aiBaseUrl;

        public AdminController(ApplicationDbContext context, IConfiguration configuration)
        {
            _context = context;
            _httpClient = new HttpClient { Timeout = TimeSpan.FromSeconds(30) };
            _aiBaseUrl = configuration["AiBackend:BaseUrl"] ?? "http://localhost:5000";
        }

        public async Task<IActionResult> Dashboard()
        {
            ViewBag.TotalUsers = await _context.Users.CountAsync();
            ViewBag.TotalProducts = await _context.Products.CountAsync();

            var orderSummaries = await _context.Orders
                .Select(o => new { o.Status, o.TotalAmount })
                .ToListAsync();

            var validOrders = orderSummaries.Where(o => o.Status != "Cancelled" && o.Status != "Returned").ToList();
            decimal totalRevenue = validOrders.Sum(o => o.TotalAmount);
            decimal completedRevenue = orderSummaries.Where(o => o.Status == "Completed").Sum(o => o.TotalAmount);
            int validOrdersCount = validOrders.Count;

            ViewBag.TotalOrders = orderSummaries.Count;
            ViewBag.TotalRevenue = totalRevenue;
            ViewBag.CompletedRevenue = completedRevenue;
            ViewBag.AvgOrderValue = validOrdersCount > 0 ? (totalRevenue / validOrdersCount) : 0m;
            ViewBag.CompletedOrdersCount = orderSummaries.Count(o => o.Status == "Completed");
            ViewBag.ShippingOrdersCount = orderSummaries.Count(o => o.Status == "Shipping" || o.Status == "Confirmed");
            ViewBag.CancelledOrdersCount = orderSummaries.Count(o => o.Status == "Cancelled");
            ViewBag.ReturnedOrdersCount = orderSummaries.Count(o => o.Status == "Returned");
            ViewBag.TotalInteractions = await _context.UserInteractions.CountAsync();

            var recentOrders = await _context.Orders
                .Include(o => o.User)
                .OrderByDescending(o => o.CreatedAt)
                .Take(8)
                .ToListAsync();

            return View(recentOrders);
        }

        // =========================================================================
        // ADMIN PRODUCT MANAGEMENT (CRUD)
        // =========================================================================
        public async Task<IActionResult> Products(int? categoryId, string? keyword, int page = 1)
        {
            int pageSize = 15;
            var query = _context.Products.Include(p => p.Category).AsQueryable();

            if (categoryId.HasValue && categoryId > 0)
            {
                query = query.Where(p => p.CategoryId == categoryId.Value);
                ViewBag.CurrentCategoryId = categoryId.Value;
            }

            if (!string.IsNullOrWhiteSpace(keyword))
            {
                query = query.Where(p => p.Name.Contains(keyword) || (p.Description != null && p.Description.Contains(keyword)));
                ViewBag.Keyword = keyword;
            }

            int totalCount = await query.CountAsync();
            var products = await query
                .OrderByDescending(p => p.CreatedAt)
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToListAsync();

            ViewBag.Categories = await _context.Categories.ToListAsync();
            ViewBag.CurrentPage = page;
            ViewBag.TotalPages = (int)Math.Ceiling((double)totalCount / pageSize);
            ViewBag.TotalCount = totalCount;

            return View(products);
        }

        [HttpGet]
        public async Task<IActionResult> CreateProduct()
        {
            ViewBag.Categories = await _context.Categories.Where(c => c.IsActive).ToListAsync();
            return View();
        }

        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> CreateProduct(Product product)
        {
            ModelState.Remove("Category");
            if (ModelState.IsValid)
            {
                product.CreatedAt = DateTime.UtcNow;
                product.UpdatedAt = DateTime.UtcNow;
                product.IsActive = true;

                _context.Products.Add(product);
                await _context.SaveChangesAsync();

                TempData["SuccessMessage"] = $"Đã thêm sản phẩm '{product.Name}' thành công!";
                return RedirectToAction("Products");
            }

            ViewBag.Categories = await _context.Categories.Where(c => c.IsActive).ToListAsync();
            return View(product);
        }

        [HttpGet]
        public async Task<IActionResult> EditProduct(int id)
        {
            var product = await _context.Products.FindAsync(id);
            if (product == null)
            {
                TempData["ErrorMessage"] = "Sản phẩm không tồn tại.";
                return RedirectToAction("Products");
            }

            ViewBag.Categories = await _context.Categories.Where(c => c.IsActive).ToListAsync();
            return View(product);
        }

        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> EditProduct(Product product)
        {
            var existingProduct = await _context.Products.FindAsync(product.ProductId);
            if (existingProduct == null)
            {
                TempData["ErrorMessage"] = "Sản phẩm không tồn tại.";
                return RedirectToAction("Products");
            }

            existingProduct.Name = product.Name;
            existingProduct.CategoryId = product.CategoryId;
            existingProduct.Price = product.Price;
            existingProduct.Stock = product.Stock;
            existingProduct.Description = product.Description;
            existingProduct.ImageUrl = product.ImageUrl;
            existingProduct.IsActive = product.IsActive;
            existingProduct.UpdatedAt = DateTime.UtcNow;

            await _context.SaveChangesAsync();

            TempData["SuccessMessage"] = $"Đã cập nhật sản phẩm '{product.Name}' thành công!";
            return RedirectToAction("Products");
        }

        [HttpPost]
        public async Task<IActionResult> DeleteProduct(int productId)
        {
            var product = await _context.Products.FindAsync(productId);
            if (product != null)
            {
                product.IsActive = !product.IsActive; // Toggle active status
                await _context.SaveChangesAsync();
                TempData["SuccessMessage"] = $"Đã {(product.IsActive ? "kích hoạt lại" : "tắt trạng thái")} sản phẩm '{product.Name}'!";
            }
            return RedirectToAction("Products");
        }

        // =========================================================================
        // ADMIN ORDER MANAGEMENT
        // =========================================================================
        public async Task<IActionResult> Orders(string? status, int page = 1)
        {
            int pageSize = 15;
            var query = _context.Orders.Include(o => o.User).Include(o => o.OrderDetails).AsQueryable();

            if (!string.IsNullOrWhiteSpace(status))
            {
                query = query.Where(o => o.Status == status);
                ViewBag.CurrentStatus = status;
            }

            int totalCount = await query.CountAsync();
            var orders = await query
                .OrderByDescending(o => o.OrderDate)
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToListAsync();

            ViewBag.CurrentPage = page;
            ViewBag.TotalPages = (int)Math.Ceiling((double)totalCount / pageSize);
            ViewBag.TotalCount = totalCount;

            return View(orders);
        }

        [HttpPost]
        public async Task<IActionResult> UpdateOrderStatus(int orderId, string status)
        {
            var order = await _context.Orders.FindAsync(orderId);
            if (order != null)
            {
                order.Status = status;
                await _context.SaveChangesAsync();
                TempData["SuccessMessage"] = $"Đã cập nhật trạng thái đơn hàng #{orderId} thành '{status}'!";
            }
            return RedirectToAction("Orders");
        }

        // Manage Users
        public async Task<IActionResult> Users()
        {
            var users = await _context.Users.OrderByDescending(u => u.CreatedAt).ToListAsync();
            return View(users);
        }

        [HttpPost]
        public async Task<IActionResult> ToggleUserStatus(int userId)
        {
            var user = await _context.Users.FindAsync(userId);
            if (user != null)
            {
                user.IsActive = !user.IsActive;
                await _context.SaveChangesAsync();
            }
            return RedirectToAction("Users");
        }

        // Manage User Interactions (Read-only view for AI data monitoring)
        public async Task<IActionResult> UserInteractions(int? userId, int? productId, int? interactionType, int page = 1)
        {
            int pageSize = 20;
            var query = _context.UserInteractions
                .Include(ui => ui.User)
                .Include(ui => ui.Product)
                .AsQueryable();

            if (userId.HasValue) query = query.Where(ui => ui.UserId == userId.Value);
            if (productId.HasValue) query = query.Where(ui => ui.ProductId == productId.Value);
            if (interactionType.HasValue) query = query.Where(ui => ui.InteractionType == interactionType.Value);

            int totalCount = await query.CountAsync();
            var list = await query
                .OrderByDescending(ui => ui.CreatedAt)
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToListAsync();

            ViewBag.CurrentPage = page;
            ViewBag.TotalPages = (int)Math.Ceiling((double)totalCount / pageSize);
            ViewBag.TotalCount = totalCount;

            return View(list);
        }

        // AI Statistics & Optimization Dashboard -> Redirect to new AdminAi Dashboard
        public IActionResult AiStats()
        {
            return RedirectToAction("Index", "AdminAi");
        }

        [HttpPost]
        public async Task<IActionResult> RunOptimization(int numAgents = 10, int iterations = 10)
        {
            try
            {
                var payload = new { num_agents = numAgents, iterations = iterations };
                var response = await _httpClient.PostAsJsonAsync($"{_aiBaseUrl}/api/optimize", payload);

                if (response.IsSuccessStatusCode)
                {
                    var result = await response.Content.ReadFromJsonAsync<dynamic>();
                    TempData["SuccessMessage"] = "Đã chạy tối ưu hóa KOA & COA thành công! Kết quả đã được áp dụng cho AI Recommender.";
                    TempData["OptimizationResultJson"] = System.Text.Json.JsonSerializer.Serialize(result);
                }
                else
                {
                    TempData["ErrorMessage"] = $"Lỗi từ AI Server: {response.StatusCode}";
                }
            }
            catch (Exception ex)
            {
                TempData["ErrorMessage"] = $"Không thể kết nối đến AI Server Flask: {ex.Message}";
            }

            return RedirectToAction("AiStats");
        }
    }
}
