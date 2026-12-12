using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Security.Claims;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartEcommerce.Data;
using SmartEcommerce.DTOs;
using SmartEcommerce.Models;
using SmartEcommerce.Services;

namespace SmartEcommerce.Controllers
{
    public class HomeController : Controller
    {
        private readonly ApplicationDbContext _context;
        private readonly IRecommendationService _recommendationService;

        public HomeController(ApplicationDbContext context, IRecommendationService recommendationService)
        {
            _context = context;
            _recommendationService = recommendationService;
        }

        public async Task<IActionResult> Index()
        {
            // Tự động làm sạch triệt để 100% các nhận xét bị lỗi font UTF-8 trong bảng dbo.Ratings của SQL Server
            var brokenRatings = await _context.Ratings
                .Where(r => r.Review != null && (r.Review.Contains("Sáº") || r.Review.Contains("pháº") || r.Review.Contains("Ã")))
                .ToListAsync();
            if (brokenRatings.Any())
            {
                foreach (var br in brokenRatings)
                {
                    br.Review = SmartEcommerce.Helpers.ProductHelper.FormatCleanReview(null, br.RatingValue, br.RatingId);
                }
                await _context.SaveChangesAsync();
            }

            var categories = await _context.Categories
                .Where(c => c.IsActive)
                .AsNoTracking()
                .ToListAsync();

            ViewBag.Categories = categories;

            // Lấy tất cả sản phẩm đang bán và còn tồn kho
            var allActiveProducts = await _context.Products
                .Include(p => p.Category)
                .Include(p => p.Ratings)
                .Where(p => p.IsActive && p.Stock > 0)
                .AsNoTracking()
                .ToListAsync();

            // Chọn sản phẩm tiêu biểu bao phủ đầy đủ cả 7 thương hiệu trên thanh lọc (Apple, Samsung, ASUS, Logitech, Anker, Sony, Ugreen) và đủ 10 danh mục
            var featuredProducts = new List<Product>();
            var brandGroups = new List<Func<Product, bool>>
            {
                p => p.Name.ToLower().Contains("iphone") || p.Name.ToLower().Contains("macbook") || p.Name.ToLower().Contains("ipad") || p.Name.ToLower().Contains("airpods") || p.Name.ToLower().Contains("apple"),
                p => p.Name.ToLower().Contains("samsung") || p.Name.ToLower().Contains("galaxy"),
                p => p.Name.ToLower().Contains("asus") || p.Name.ToLower().Contains("rog") || p.Name.ToLower().Contains("zenbook") || p.Name.ToLower().Contains("tuf"),
                p => p.Name.ToLower().Contains("logitech"),
                p => p.Name.ToLower().Contains("anker"),
                p => p.Name.ToLower().Contains("sony"),
                p => p.Name.ToLower().Contains("ugreen")
            };

            foreach (var matcher in brandGroups)
            {
                var matches = allActiveProducts
                    .Where(p => matcher(p) && !featuredProducts.Any(fp => fp.ProductId == p.ProductId))
                    .Take(3)
                    .ToList();
                featuredProducts.AddRange(matches);
            }

            // Đảm bảo mỗi danh mục trong 10 danh mục bên trái đều có ít nhất 2 sản phẩm hiển thị khi lọc
            foreach (var cat in categories)
            {
                int existingInCat = featuredProducts.Count(fp => fp.CategoryId == cat.CategoryId);
                if (existingInCat < 2)
                {
                    var catMatches = allActiveProducts
                        .Where(p => p.CategoryId == cat.CategoryId && !featuredProducts.Any(fp => fp.ProductId == p.ProductId))
                        .Take(2 - existingInCat)
                        .ToList();
                    featuredProducts.AddRange(catMatches);
                }
            }

            // AI Recommendations kèm lời giải thích (Explainable AI) & Ràng buộc tồn kho (Stock > 0)
            List<RecommendedProductViewModel> recommendedViewModels = new List<RecommendedProductViewModel>();
            int currentUserId = 0;

            int? recentCategoryId = null;
            int? recentProductId = null;

            if (Request.Cookies.TryGetValue("LastViewedCategoryId", out string? cookieCatStr) &&
                int.TryParse(cookieCatStr, out int parsedCatId) && parsedCatId > 0)
            {
                recentCategoryId = parsedCatId;
            }
            if (Request.Cookies.TryGetValue("LastViewedProductId", out string? cookieProdStr) &&
                int.TryParse(cookieProdStr, out int parsedProdId) && parsedProdId > 0)
            {
                recentProductId = parsedProdId;
            }

            if (User.Identity != null && User.Identity.IsAuthenticated)
            {
                var userIdClaim = User.FindFirst(ClaimTypes.NameIdentifier);
                if (userIdClaim != null && int.TryParse(userIdClaim.Value, out currentUserId) && currentUserId > 0)
                {
                    var latestInteraction = await _context.UserInteractions
                        .Include(ui => ui.Product)
                        .Where(ui => ui.UserId == currentUserId)
                        .OrderByDescending(ui => ui.CreatedAt)
                        .ThenByDescending(ui => ui.InteractionId)
                        .AsNoTracking()
                        .FirstOrDefaultAsync();

                    if (latestInteraction?.Product != null)
                    {
                        recentCategoryId = latestInteraction.Product.CategoryId;
                        recentProductId = latestInteraction.ProductId;
                    }

                    // 1. Gọi sang Python Flask AI Engine (< 50ms)
                    var recommendedItems = await _recommendationService.GetRecommendedItemsWithReasonAsync(currentUserId, topN: 4);
                    if (recommendedItems != null && recommendedItems.Any())
                    {
                        var recommendedIds = recommendedItems.Select(x => x.ProductId).ToList();

                        var productsFromDb = allActiveProducts
                            .Where(p => recommendedIds.Contains(p.ProductId))
                            .ToList();

                        foreach (var recItem in recommendedItems)
                        {
                            var prod = productsFromDb.FirstOrDefault(p => p.ProductId == recItem.ProductId);
                            if (prod != null)
                            {
                                recommendedViewModels.Add(new RecommendedProductViewModel
                                {
                                    Product = prod,
                                    RecommendReason = !string.IsNullOrWhiteSpace(recItem.Reason)
                                        ? recItem.Reason
                                        : $"Gợi ý vì bạn vừa quan tâm {prod.Category?.Name ?? "sản phẩm cùng loại"}"
                                });
                            }
                        }
                    }
                }
            }

            // 2. Bổ sung gợi ý đa dạng cho Guest (chưa đăng nhập) hoặc fallback:
            //    1 sản phẩm cùng danh mục vừa xem + 2 sản phẩm thường mua kèm (danh mục bổ trợ) + 1 sản phẩm nổi bật
            if (recentCategoryId.HasValue && recentCategoryId.Value > 0 && recommendedViewModels.Count < 4)
            {
                var usedIds = recommendedViewModels.Select(vm => vm.Product.ProductId).ToHashSet();
                if (recentProductId.HasValue) usedIds.Add(recentProductId.Value);

                var recentCatObj = categories.FirstOrDefault(c => c.CategoryId == recentCategoryId.Value);
                string recentCatName = recentCatObj?.Name ?? "thiết bị này";

                // A. 1 sản phẩm cùng danh mục vừa xem (nếu chưa có)
                if (!recommendedViewModels.Any(vm => vm.Product.CategoryId == recentCategoryId.Value))
                {
                    var sameCatProd = allActiveProducts
                        .Where(p => p.CategoryId == recentCategoryId.Value && !usedIds.Contains(p.ProductId))
                        .OrderByDescending(p => p.Stock)
                        .FirstOrDefault();

                    if (sameCatProd != null)
                    {
                        recommendedViewModels.Add(new RecommendedProductViewModel
                        {
                            Product = sameCatProd,
                            RecommendReason = $"Gợi ý vì bạn vừa quan tâm {recentCatName}"
                        });
                        usedIds.Add(sameCatProd.ProductId);
                    }
                }

                // B. 2 sản phẩm mua kèm / tương thích thuộc danh mục bổ trợ khác nhau
                if (RecommendationService.ComplementaryCategories.TryGetValue(recentCategoryId.Value, out var compCatIds))
                {
                    foreach (var compCatId in compCatIds)
                    {
                        if (recommendedViewModels.Count >= 4) break;
                        if (recommendedViewModels.Any(vm => vm.Product.CategoryId == compCatId)) continue;

                        var compProd = allActiveProducts
                            .Where(p => p.CategoryId == compCatId && !usedIds.Contains(p.ProductId))
                            .OrderByDescending(p => p.Stock)
                            .FirstOrDefault();

                        if (compProd != null)
                        {
                            string compReason = recommendedViewModels.Count == 1
                                ? $"Thường được mua kèm với {recentCatName}"
                                : $"Thiết bị liên quan & tương thích {recentCatName}";

                            recommendedViewModels.Add(new RecommendedProductViewModel
                            {
                                Product = compProd,
                                RecommendReason = compReason
                            });
                            usedIds.Add(compProd.ProductId);
                        }
                    }
                }
            }

            // 3. Fallback cho khách mới tinh (Cold-start): Chọn đa dạng 4 sản phẩm từ các danh mục chính (Điện thoại, Laptop, Tai nghe, Máy tính bảng)
            if (recommendedViewModels.Count < 4)
            {
                var existingIds = recommendedViewModels.Select(vm => vm.Product.ProductId).ToHashSet();
                var diverseFallback = allActiveProducts
                    .Where(p => !existingIds.Contains(p.ProductId))
                    .GroupBy(p => p.CategoryId)
                    .OrderBy(g => g.Key)
                    .Select(g => g.Skip(1).FirstOrDefault() ?? g.First())
                    .Take(4 - recommendedViewModels.Count)
                    .ToList();

                foreach (var p in diverseFallback)
                {
                    recommendedViewModels.Add(new RecommendedProductViewModel
                    {
                        Product = p,
                        RecommendReason = "Sản phẩm nổi bật được đánh giá cao"
                    });
                }
            }

            ViewBag.RecommendedProductViewModels = recommendedViewModels;
            ViewBag.RecommendedProducts = recommendedViewModels.Select(vm => vm.Product).ToList();

            return View(featuredProducts);
        }

        public IActionResult Privacy()
        {
            return View();
        }

        [ResponseCache(Duration = 0, Location = ResponseCacheLocation.None, NoStore = true)]
        public IActionResult Error()
        {
            return View(new ErrorViewModel { RequestId = Activity.Current?.Id ?? HttpContext.TraceIdentifier });
        }
    }

    public class ErrorViewModel
    {
        public string? RequestId { get; set; }
        public bool ShowRequestId => !string.IsNullOrEmpty(RequestId);
    }
}
