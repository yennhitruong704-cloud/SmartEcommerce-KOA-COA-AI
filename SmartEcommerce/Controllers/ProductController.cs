using System;
using System.Linq;
using System.Security.Claims;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using SmartEcommerce.Data;
using SmartEcommerce.Models;
using SmartEcommerce.Services;

namespace SmartEcommerce.Controllers
{
    public class ProductController : Controller
    {
        private readonly ApplicationDbContext _context;
        private readonly IInteractionService _interactionService;
        private readonly IMemoryCache _cache;

        public ProductController(
            ApplicationDbContext context,
            IInteractionService interactionService,
            IMemoryCache cache)
        {
            _context = context;
            _interactionService = interactionService;
            _cache = cache;
        }

        public async Task<IActionResult> Index(int? categoryId, string? keyword, decimal? minPrice, decimal? maxPrice, int page = 1)
        {
            int pageSize = 12;
            var query = _context.Products
                .Include(p => p.Category)
                .Include(p => p.Ratings)
                .Where(p => p.IsActive)
                .AsQueryable();

            if (categoryId.HasValue && categoryId > 0)
            {
                query = query.Where(p => p.CategoryId == categoryId.Value);
                ViewBag.CurrentCategoryId = categoryId.Value;

                // Ghi nhận danh mục vừa quan tâm vào Cookie để cả Guest lẫn User đều nhận được gợi ý tức thì
                Response.Cookies.Append("LastViewedCategoryId", categoryId.Value.ToString(), new CookieOptions
                {
                    Expires = DateTimeOffset.UtcNow.AddDays(7),
                    IsEssential = true
                });

                if (User.Identity != null && User.Identity.IsAuthenticated)
                {
                    var uidClaim = User.FindFirst(ClaimTypes.NameIdentifier);
                    if (uidClaim != null && int.TryParse(uidClaim.Value, out int uid) && uid > 0)
                    {
                        _cache.Remove($"rec_user_{uid}");
                    }
                }
            }

            if (!string.IsNullOrWhiteSpace(keyword))
            {
                query = query.Where(p => p.Name.Contains(keyword) || (p.Description != null && p.Description.Contains(keyword)));
                ViewBag.Keyword = keyword;
            }

            var allMatching = await query
                .OrderByDescending(p => p.CreatedAt)
                .ToListAsync();

            if (minPrice.HasValue)
            {
                allMatching = allMatching.Where(p => p.Price >= minPrice.Value).ToList();
            }

            if (maxPrice.HasValue)
            {
                allMatching = allMatching.Where(p => p.Price <= maxPrice.Value).ToList();
            }

            int totalItems = allMatching.Count;
            var products = allMatching
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToList();

            ViewBag.Categories = await _context.Categories.Where(c => c.IsActive).ToListAsync();
            ViewBag.CurrentPage = page;
            ViewBag.TotalPages = (int)Math.Ceiling((double)totalItems / pageSize);

            return View(products);
        }

        public async Task<IActionResult> Details(int id)
        {
            try
            {
                var product = await _context.Products
                    .Include(p => p.Category)
                    .Include(p => p.Ratings).ThenInclude(r => r.User)
                    .FirstOrDefaultAsync(p => p.ProductId == id);

                if (product == null)
                {
                    TempData["ErrorMessage"] = $"Không tìm thấy sản phẩm mã #{id}.";
                    return RedirectToAction("Index");
                }

                // Tự động chuẩn hóa và sửa sạch các nhận xét bị lỗi font UTF-8/Latin-1 trong bảng Ratings của SQL Server
                if (product.Ratings != null && product.Ratings.Any())
                {
                    bool fixedAnyReview = false;
                    foreach (var r in product.Ratings)
                    {
                        if (SmartEcommerce.Helpers.ProductHelper.IsMojibakeText(r.Review))
                        {
                            r.Review = SmartEcommerce.Helpers.ProductHelper.FormatCleanReview(null, r.RatingValue, r.RatingId);
                            fixedAnyReview = true;
                        }
                        if (r.User != null && SmartEcommerce.Helpers.ProductHelper.IsMojibakeText(r.User.FullName))
                        {
                            r.User.FullName = $"Khách hàng {r.UserId}";
                            fixedAnyReview = true;
                        }
                    }
                    if (fixedAnyReview)
                    {
                        await _context.SaveChangesAsync();
                    }
                }

                // Lưu danh mục & sản phẩm vừa xem vào Cookie (hỗ trợ cả Guest lẫn Logged-in User)
                var cookieOptions = new CookieOptions
                {
                    Expires = DateTimeOffset.UtcNow.AddDays(7),
                    IsEssential = true
                };
                Response.Cookies.Append("LastViewedCategoryId", product.CategoryId.ToString(), cookieOptions);
                Response.Cookies.Append("LastViewedProductId", product.ProductId.ToString(), cookieOptions);

                // 1. Lưu tương tác "View" (InteractionType = 1, Score = 1.0) vào SQL Server
                // 2. Xóa ngay cache gợi ý của user đó: _cache.Remove($"rec_user_{userId}")
                if (User.Identity != null && User.Identity.IsAuthenticated)
                {
                    var userIdClaim = User.FindFirst(ClaimTypes.NameIdentifier);
                    if (userIdClaim != null && int.TryParse(userIdClaim.Value, out int userId) && userId > 0)
                    {
                        await _interactionService.LogInteractionAsync(
                            userId: userId,
                            productId: id,
                            interactionType: 1, // 1 = View ("Xem chi tiết")
                            baselineScore: 1.0
                        );

                        _cache.Remove($"rec_user_{userId}");
                    }
                }

                // Kết hợp 2 sản phẩm cùng danh mục + 2 sản phẩm thường mua kèm (khác danh mục)
                var sameCatRelated = await _context.Products
                    .Include(p => p.Category)
                    .Include(p => p.Ratings)
                    .Where(p => p.CategoryId == product.CategoryId && p.ProductId != product.ProductId && p.IsActive && p.Stock > 0)
                    .Take(2)
                    .ToListAsync();

                var relatedProducts = new System.Collections.Generic.List<Product>(sameCatRelated);
                var pickedRelatedIds = relatedProducts.Select(p => p.ProductId).ToHashSet();
                pickedRelatedIds.Add(product.ProductId);

                if (RecommendationService.ComplementaryCategories.TryGetValue(product.CategoryId, out var compCats))
                {
                    var compProducts = await _context.Products
                        .Include(p => p.Category)
                        .Include(p => p.Ratings)
                        .Where(p => compCats.Contains(p.CategoryId) && p.IsActive && p.Stock > 0 && !pickedRelatedIds.Contains(p.ProductId))
                        .ToListAsync();

                    foreach (var ccId in compCats)
                    {
                        if (relatedProducts.Count >= 4) break;
                        var match = compProducts.FirstOrDefault(p => p.CategoryId == ccId && !pickedRelatedIds.Contains(p.ProductId));
                        if (match != null)
                        {
                            relatedProducts.Add(match);
                            pickedRelatedIds.Add(match.ProductId);
                        }
                    }
                }

                if (relatedProducts.Count < 4)
                {
                    var extraSameCat = await _context.Products
                        .Include(p => p.Category)
                        .Include(p => p.Ratings)
                        .Where(p => p.IsActive && p.Stock > 0 && !pickedRelatedIds.Contains(p.ProductId))
                        .Take(4 - relatedProducts.Count)
                        .ToListAsync();
                    relatedProducts.AddRange(extraSameCat);
                }

                ViewBag.RelatedProducts = relatedProducts;

                return View(product);
            }
            catch (Exception ex)
            {
                TempData["ErrorMessage"] = $"Lỗi khi tải thông tin sản phẩm: {ex.Message}";
                return RedirectToAction("Index");
            }
        }

        [HttpPost]
        [Authorize]
        public async Task<IActionResult> AddRating(int productId, int ratingValue, string? review)
        {
            var userIdClaim = User.FindFirst(ClaimTypes.NameIdentifier);
            if (userIdClaim == null || !int.TryParse(userIdClaim.Value, out int userId))
            {
                return RedirectToAction("Login", "Account");
            }

            if (ratingValue < 1 || ratingValue > 5)
            {
                TempData["ErrorMessage"] = "Số sao đánh giá từ 1 đến 5.";
                return RedirectToAction("Details", new { id = productId });
            }

            var existingRating = await _context.Ratings.FirstOrDefaultAsync(r => r.UserId == userId && r.ProductId == productId);
            if (existingRating != null)
            {
                existingRating.RatingValue = ratingValue;
                existingRating.Review = review;
                existingRating.CreatedAt = DateTime.UtcNow;
            }
            else
            {
                var rating = new Rating
                {
                    UserId = userId,
                    ProductId = productId,
                    RatingValue = ratingValue,
                    Review = review,
                    CreatedAt = DateTime.UtcNow
                };
                _context.Ratings.Add(rating);
            }

            await _context.SaveChangesAsync();

            await _interactionService.LogInteractionAsync(
                userId: userId,
                productId: productId,
                interactionType: 4,
                baselineScore: ratingValue
            );
            _cache.Remove($"rec_user_{userId}");

            TempData["SuccessMessage"] = "Cảm ơn bạn đã gửi đánh giá sản phẩm!";
            return RedirectToAction("Details", new { id = productId });
        }
    }
}
