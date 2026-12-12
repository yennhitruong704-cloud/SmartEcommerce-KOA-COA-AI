using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Net.Http.Json;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using SmartEcommerce.Data;
using SmartEcommerce.DTOs;
using SmartEcommerce.Models;

namespace SmartEcommerce.Services
{
    public interface IRecommendationService
    {
        Task<List<RecommendedItemDto>> GetRecommendedItemsWithReasonAsync(int userId, int topN = 5);
        Task<List<int>> GetRecommendedProductIdsAsync(int userId, int topN = 5);
        void InvalidateUserCache(int userId);
    }

    public class RecommendationService : IRecommendationService
    {
        private readonly HttpClient _httpClient;
        private readonly IMemoryCache _cache;
        private readonly IServiceScopeFactory _scopeFactory;
        private readonly ILogger<RecommendationService> _logger;
        private readonly string _aiApiBaseUrl;
        private static readonly TimeSpan CacheDuration = TimeSpan.FromMinutes(5);

        // Tech Ecosystem Complementary Categories (Cross-sell / Frequently Bought Together mapping)
        public static readonly Dictionary<int, int[]> ComplementaryCategories = new()
        {
            { 1,  new[] { 10, 4, 3 } },  // Điện thoại -> Phụ kiện ĐT, Tai nghe, Máy tính bảng
            { 2,  new[] { 6, 5, 8, 7 } }, // Laptop -> Chuột, Bàn phím, Phụ kiện MT, Màn hình
            { 3,  new[] { 4, 10, 5 } },  // Máy tính bảng -> Tai nghe, Phụ kiện ĐT, Bàn phím
            { 4,  new[] { 10, 1, 3 } },  // Tai nghe -> Phụ kiện ĐT, Điện thoại, Máy tính bảng
            { 5,  new[] { 6, 7, 8, 2 } }, // Bàn phím -> Chuột, Màn hình, Phụ kiện MT, Laptop
            { 6,  new[] { 5, 8, 7, 2 } }, // Chuột -> Bàn phím, Phụ kiện MT, Màn hình, Laptop
            { 7,  new[] { 8, 5, 6, 2 } }, // Màn hình -> Phụ kiện MT (Arm/Hub), Bàn phím, Chuột, Laptop
            { 8,  new[] { 2, 7, 6, 5 } }, // Phụ kiện MT -> Laptop, Màn hình, Chuột, Bàn phím
            { 9,  new[] { 2, 8, 1 } },   // Thiết bị mạng -> Laptop, Phụ kiện MT, Điện thoại
            { 10, new[] { 1, 4, 3 } }    // Phụ kiện ĐT -> Điện thoại, Tai nghe, Máy tính bảng
        };

        public RecommendationService(
            HttpClient httpClient,
            IMemoryCache cache,
            IServiceScopeFactory scopeFactory,
            IConfiguration configuration,
            ILogger<RecommendationService> logger)
        {
            _httpClient = httpClient;
            _cache = cache;
            _scopeFactory = scopeFactory;
            _logger = logger;
            _aiApiBaseUrl = configuration["AiBackend:BaseUrl"] ?? "http://localhost:5000";
            _httpClient.Timeout = TimeSpan.FromMilliseconds(1500);
        }

        public async Task<List<RecommendedItemDto>> GetRecommendedItemsWithReasonAsync(int userId, int topN = 5)
        {
            if (userId <= 0)
            {
                return new List<RecommendedItemDto>();
            }

            string cacheKey = $"rec_user_{userId}";

            if (_cache.TryGetValue(cacheKey, out List<RecommendedItemDto>? cachedItems) && cachedItems != null && cachedItems.Any())
            {
                return cachedItems.Take(topN).ToList();
            }

            try
            {
                var requestPayload = new RecommendationRequest
                {
                    UserId = userId,
                    TopN = topN
                };

                using var cts = new CancellationTokenSource(TimeSpan.FromMilliseconds(1500));
                var response = await _httpClient.PostAsJsonAsync(
                    $"{_aiApiBaseUrl}/api/recommend/hybrid",
                    requestPayload,
                    cts.Token
                );

                if (response.IsSuccessStatusCode)
                {
                    var result = await response.Content.ReadFromJsonAsync<RecommendationResponse>(cancellationToken: cts.Token);
                    if (result != null && result.Status == "success")
                    {
                        List<RecommendedItemDto> items = new List<RecommendedItemDto>();

                        if (result.Recommendations != null && result.Recommendations.Any())
                        {
                            items = result.Recommendations;
                        }
                        else if (result.RecommendedProducts != null && result.RecommendedProducts.Any())
                        {
                            items = result.RecommendedProducts;
                        }
                        else if (result.RecommendedProductIds != null && result.RecommendedProductIds.Any())
                        {
                            items = result.RecommendedProductIds
                                .Select(id => new RecommendedItemDto
                                {
                                    ProductId = id,
                                    Reason = "Nhiều khách hàng có gu giống bạn đã chọn"
                                })
                                .ToList();
                        }

                        if (items.Any())
                        {
                            _cache.Set(cacheKey, items, new MemoryCacheEntryOptions().SetAbsoluteExpiration(CacheDuration));
                            return items.Take(topN).ToList();
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                _logger.LogInformation($"Using built-in KOA-COA hybrid engine ({ex.Message}).");
            }

            var builtInItems = await ComputeBuiltInHybridKoaCoaAsync(userId, topN);
            if (builtInItems.Any())
            {
                _cache.Set(cacheKey, builtInItems, new MemoryCacheEntryOptions().SetAbsoluteExpiration(CacheDuration));
            }
            return builtInItems;
        }

        private async Task<List<RecommendedItemDto>> ComputeBuiltInHybridKoaCoaAsync(int userId, int topN)
        {
            using var scope = _scopeFactory.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<ApplicationDbContext>();

            var activeProducts = await db.Products
                .Include(p => p.Category)
                .Include(p => p.Ratings)
                .Where(p => p.IsActive && p.Stock > 0)
                .AsNoTracking()
                .ToListAsync();

            if (!activeProducts.Any())
            {
                return new List<RecommendedItemDto>();
            }

            var allInteractions = await db.UserInteractions
                .AsNoTracking()
                .ToListAsync();

            var allOrderDetails = await db.OrderDetails
                .Select(od => new { od.OrderId, od.ProductId })
                .AsNoTracking()
                .ToListAsync();

            var userHistory = allInteractions
                .Where(i => i.UserId == userId)
                .OrderByDescending(i => i.CreatedAt)
                .ThenByDescending(i => i.InteractionId)
                .ToList();

            var productMap = activeProducts.ToDictionary(p => p.ProductId);

            // Converged KOA-COA optimal weights
            const double W1_UserKnn = 0.2845;
            const double W2_ContentAndComplementary = 0.3412;
            const double W3_CoPurchasePopularity = 0.2741;
            const double W4_Quality = 0.1002;

            // 1. User's recent & historical preferences
            var userCatScores = new Dictionary<int, double>();
            int? latestProductId = null;
            int? latestCatId = null;
            string? latestCatName = null;
            decimal latestPrice = 0m;

            foreach (var h in userHistory)
            {
                if (productMap.TryGetValue(h.ProductId, out var hp))
                {
                    if (!latestProductId.HasValue)
                    {
                        latestProductId = hp.ProductId;
                        latestCatId = hp.CategoryId;
                        latestCatName = hp.Category?.Name;
                        latestPrice = hp.Price;
                    }
                    double weight = h.InteractionType switch
                    {
                        3 => 4.3696, // Purchase
                        2 => 3.8950, // AddToCart
                        4 => 2.5000, // Rating
                        _ => 0.7354  // View
                    };
                    userCatScores[hp.CategoryId] = userCatScores.GetValueOrDefault(hp.CategoryId) + weight;
                }
            }

            double maxCatScore = userCatScores.Values.Any() ? userCatScores.Values.Max() : 1.0;

            // 2. Co-purchase / Co-interaction signal (Frequently Bought Together with the latest viewed/interacted item)
            var coPurchaseScores = new Dictionary<int, double>();
            if (latestProductId.HasValue)
            {
                // A. Real co-occurrence in the same orders (OrderDetails)
                var ordersWithLatest = allOrderDetails
                    .Where(od => od.ProductId == latestProductId.Value)
                    .Select(od => od.OrderId)
                    .ToHashSet();

                foreach (var od in allOrderDetails.Where(x => ordersWithLatest.Contains(x.OrderId) && x.ProductId != latestProductId.Value))
                {
                    coPurchaseScores[od.ProductId] = coPurchaseScores.GetValueOrDefault(od.ProductId) + 5.0;
                }

                // B. Users who interacted with the same product OR same category also interacted with these items
                var usersWhoViewedLatest = allInteractions
                    .Where(i => i.UserId != userId && i.ProductId == latestProductId.Value)
                    .Select(i => i.UserId)
                    .ToHashSet();

                if (usersWhoViewedLatest.Count < 3 && latestCatId.HasValue)
                {
                    var catProdIds = activeProducts.Where(p => p.CategoryId == latestCatId.Value).Select(p => p.ProductId).ToHashSet();
                    foreach (var uid in allInteractions.Where(i => i.UserId != userId && catProdIds.Contains(i.ProductId)).Select(i => i.UserId))
                    {
                        usersWhoViewedLatest.Add(uid);
                    }
                }

                foreach (var i in allInteractions.Where(x => usersWhoViewedLatest.Contains(x.UserId) && x.ProductId != latestProductId.Value))
                {
                    double w = i.InteractionType == 3 ? 3.5 : (i.InteractionType == 2 ? 2.0 : 0.8);
                    coPurchaseScores[i.ProductId] = coPurchaseScores.GetValueOrDefault(i.ProductId) + w;
                }
            }
            double maxCoPurchase = coPurchaseScores.Values.Any() ? coPurchaseScores.Values.Max() : 1.0;

            // 3. Collaborative User-KNN signal (Cosine-weighted peers across user's full history)
            var userProdSet = userHistory.Select(h => h.ProductId).ToHashSet();
            var peerOverlapCounts = allInteractions
                .Where(i => i.UserId != userId && userProdSet.Contains(i.ProductId))
                .GroupBy(i => i.UserId)
                .ToDictionary(g => g.Key, g => (double)g.Select(x => x.ProductId).Distinct().Count());

            var cfScores = new Dictionary<int, double>();
            foreach (var i in allInteractions.Where(x => peerOverlapCounts.ContainsKey(x.UserId)))
            {
                double simWeight = peerOverlapCounts[i.UserId];
                cfScores[i.ProductId] = cfScores.GetValueOrDefault(i.ProductId) + (simWeight * i.InteractionScore);
            }
            double maxCf = cfScores.Values.Any() ? cfScores.Values.Max() : 1.0;

            // 4. Global popularity signal
            var popScores = allInteractions
                .GroupBy(i => i.ProductId)
                .ToDictionary(g => g.Key, g => g.Sum(x => x.InteractionScore));
            double maxPop = popScores.Values.Any() ? popScores.Values.Max() : 1.0;

            // Complementary category set for the latest viewed category
            var compCats = (latestCatId.HasValue && ComplementaryCategories.TryGetValue(latestCatId.Value, out var cc))
                ? cc
                : Array.Empty<int>();

            var candidates = new List<(Product Prod, double BaseScore, double SameCatScore, double BoughtTogetherScore, double CfScore, bool IsSameCat, bool IsComplementary)>();

            foreach (var prod in activeProducts)
            {
                if (latestProductId.HasValue && prod.ProductId == latestProductId.Value) continue;

                double sCf = cfScores.GetValueOrDefault(prod.ProductId) / maxCf;
                double sCoBuy = coPurchaseScores.GetValueOrDefault(prod.ProductId) / maxCoPurchase;
                double sCat = userCatScores.GetValueOrDefault(prod.CategoryId) / maxCatScore;
                double sPop = popScores.GetValueOrDefault(prod.ProductId) / maxPop;
                double avgRating = (prod.Ratings != null && prod.Ratings.Any())
                    ? prod.Ratings.Average(r => (double)r.RatingValue) / 5.0
                    : 0.92;
                double invBoost = prod.Stock >= 20 ? 0.05 : 0.0;

                bool isSameCat = latestCatId.HasValue && prod.CategoryId == latestCatId.Value;
                bool isComplementary = compCats.Contains(prod.CategoryId);

                double priceSimilarity = (latestPrice > 0m)
                    ? Math.Max(0.0, 1.0 - (double)Math.Abs(prod.Price - latestPrice) / (double)Math.Max(1m, latestPrice))
                    : 0.5;

                double sameCatScore = isSameCat
                    ? (0.55 * priceSimilarity + 0.25 * sPop + 0.20 * avgRating + invBoost)
                    : 0.0;

                double compBonus = isComplementary ? (compCats[0] == prod.CategoryId ? 0.45 : 0.30) : 0.0;
                double boughtTogetherScore = (!isSameCat)
                    ? (0.45 * sCoBuy + compBonus + 0.15 * sPop + 0.10 * avgRating + invBoost)
                    : 0.0;

                double cfCrossScore = (!isSameCat)
                    ? (0.60 * sCf + 0.20 * sCat + 0.10 * sPop + 0.10 * avgRating + invBoost)
                    : 0.0;

                double baseHybridScore = (W1_UserKnn * sCf)
                                       + (W2_ContentAndComplementary * Math.Max(sCat, compBonus))
                                       + (W3_CoPurchasePopularity * Math.Max(sCoBuy, sPop))
                                       + (W4_Quality * avgRating)
                                       + invBoost;

                candidates.Add((prod, baseHybridScore, sameCatScore, boughtTogetherScore, cfCrossScore, isSameCat, isComplementary));
            }

            // =========================================================================
            // MULTI-STRATEGY DIVERSITY RE-RANKING (Ensures 4 slots showcase ALL 4 signals:
            //   Slot 1: Content-Based Same Category ("Gợi ý vì bạn vừa quan tâm ...")
            //   Slot 2: Co-Purchase / Bought Together ("Thường mua kèm với ...")
            //   Slot 3: User-KNN Collaborative Filtering ("Người dùng cùng gu đã chọn")
            //   Slot 4: Ecosystem Cross-Category / Discovery ("Sản phẩm liên quan / Nổi bật")
            // =========================================================================
            var selected = new List<RecommendedItemDto>();
            var pickedIds = new HashSet<int>();
            var pickedCatCounts = new Dictionary<int, int>();

            void AddCandidate(Product p, string reason)
            {
                selected.Add(new RecommendedItemDto
                {
                    ProductId = p.ProductId,
                    Reason = reason
                });
                pickedIds.Add(p.ProductId);
                pickedCatCounts[p.CategoryId] = pickedCatCounts.GetValueOrDefault(p.CategoryId) + 1;
            }

            string cleanLatestCat = !string.IsNullOrWhiteSpace(latestCatName) ? latestCatName : "sản phẩm này";

            // Slot 1: Best Content-Based alternative in the same category just viewed
            if (selected.Count < topN && latestCatId.HasValue)
            {
                var bestSameCat = candidates
                    .Where(c => c.IsSameCat && !pickedIds.Contains(c.Prod.ProductId))
                    .OrderByDescending(c => c.SameCatScore)
                    .FirstOrDefault();

                if (bestSameCat.Prod != null)
                {
                    AddCandidate(bestSameCat.Prod, $"Gợi ý vì bạn vừa quan tâm {cleanLatestCat}");
                }
            }

            // Slot 2: Best Frequently Bought Together / Complementary item (DIFFERENT category)
            if (selected.Count < topN && latestCatId.HasValue)
            {
                var bestBoughtTogether = candidates
                    .Where(c => !c.IsSameCat && !pickedIds.Contains(c.Prod.ProductId) && (c.IsComplementary || c.BoughtTogetherScore > 0.25))
                    .OrderByDescending(c => c.BoughtTogetherScore)
                    .FirstOrDefault();

                if (bestBoughtTogether.Prod != null)
                {
                    AddCandidate(bestBoughtTogether.Prod, $"Thường được mua kèm với {cleanLatestCat}");
                }
            }

            // Slot 3: Best User-KNN Collaborative Filtering pick (prefers a fresh category not yet picked)
            if (selected.Count < topN)
            {
                var bestCf = candidates
                    .Where(c => !c.IsSameCat && !pickedIds.Contains(c.Prod.ProductId) && pickedCatCounts.GetValueOrDefault(c.Prod.CategoryId) == 0)
                    .OrderByDescending(c => c.CfScore)
                    .FirstOrDefault();

                if (bestCf.Prod != null)
                {
                    AddCandidate(bestCf.Prod, "Nhiều khách hàng có gu giống bạn đã chọn");
                }
            }

            // Slot 4+: 2nd Complementary Ecosystem item OR diverse high-scoring Hybrid item
            while (selected.Count < topN)
            {
                var nextDiverse = candidates
                    .Where(c => !pickedIds.Contains(c.Prod.ProductId) && pickedCatCounts.GetValueOrDefault(c.Prod.CategoryId) == 0)
                    .OrderByDescending(c => c.IsComplementary ? (c.BoughtTogetherScore + 0.15) : c.BaseScore)
                    .FirstOrDefault();

                if (nextDiverse.Prod == null)
                {
                    nextDiverse = candidates
                        .Where(c => !pickedIds.Contains(c.Prod.ProductId))
                        .OrderByDescending(c => c.BaseScore)
                        .FirstOrDefault();
                }

                if (nextDiverse.Prod == null) break;

                string reason = nextDiverse.IsComplementary && latestCatId.HasValue
                    ? $"Phụ kiện & thiết bị liên quan {cleanLatestCat}"
                    : (nextDiverse.IsSameCat && latestCatId.HasValue
                        ? $"Gợi ý tương tự {cleanLatestCat}"
                        : "Sản phẩm nổi bật được đánh giá cao");

                AddCandidate(nextDiverse.Prod, reason);
            }

            return selected;
        }

        public async Task<List<int>> GetRecommendedProductIdsAsync(int userId, int topN = 5)
        {
            var items = await GetRecommendedItemsWithReasonAsync(userId, topN);
            return items.Select(i => i.ProductId).ToList();
        }

        public void InvalidateUserCache(int userId)
        {
            if (userId > 0)
            {
                _cache.Remove($"rec_user_{userId}");
            }
        }
    }
}
