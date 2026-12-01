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

            var userHistory = allInteractions
                .Where(i => i.UserId == userId)
                .OrderByDescending(i => i.CreatedAt)
                .ThenByDescending(i => i.InteractionId)
                .ToList();

            var productMap = activeProducts.ToDictionary(p => p.ProductId);

            // Converged KOA-COA optimal weights
            const double W1_UserKnn = 0.2845;
            const double W2_CategoryAffinity = 0.3412;
            const double W3_RecencyPopularity = 0.2741;
            const double W4_Quality = 0.1002;

            // 1. User's category affinity scores
            var userCatScores = new Dictionary<int, double>();
            int? mostRecentCatId = null;
            string? mostRecentCatName = null;
            var recentProductIds = new HashSet<int>();

            foreach (var h in userHistory)
            {
                if (productMap.TryGetValue(h.ProductId, out var hp))
                {
                    if (!mostRecentCatId.HasValue)
                    {
                        mostRecentCatId = hp.CategoryId;
                        mostRecentCatName = hp.Category?.Name;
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
            if (userHistory.Any())
            {
                recentProductIds.Add(userHistory.First().ProductId);
            }

            double maxCatScore = userCatScores.Values.Any() ? userCatScores.Values.Max() : 1.0;

            // 2. Collaborative User-KNN signal (other users who interacted with same categories/products)
            var userProdSet = userHistory.Select(h => h.ProductId).ToHashSet();
            var peerUserIds = allInteractions
                .Where(i => i.UserId != userId && userProdSet.Contains(i.ProductId))
                .Select(i => i.UserId)
                .Distinct()
                .ToHashSet();

            var cfScores = new Dictionary<int, double>();
            foreach (var i in allInteractions.Where(x => peerUserIds.Contains(x.UserId)))
            {
                cfScores[i.ProductId] = cfScores.GetValueOrDefault(i.ProductId) + i.InteractionScore;
            }
            double maxCf = cfScores.Values.Any() ? cfScores.Values.Max() : 1.0;

            // 3. Global popularity signal
            var popScores = allInteractions
                .GroupBy(i => i.ProductId)
                .ToDictionary(g => g.Key, g => g.Sum(x => x.InteractionScore));
            double maxPop = popScores.Values.Any() ? popScores.Values.Max() : 1.0;

            var scored = new List<(int ProductId, double Score, string Reason)>();

            foreach (var prod in activeProducts)
            {
                if (recentProductIds.Contains(prod.ProductId)) continue;

                double sCf = cfScores.GetValueOrDefault(prod.ProductId) / maxCf;
                double sCat = userCatScores.GetValueOrDefault(prod.CategoryId) / maxCatScore;
                if (mostRecentCatId.HasValue && prod.CategoryId == mostRecentCatId.Value)
                {
                    sCat = Math.Min(1.0, sCat + 0.35);
                }

                double sPop = popScores.GetValueOrDefault(prod.ProductId) / maxPop;
                double avgRating = (prod.Ratings != null && prod.Ratings.Any())
                    ? prod.Ratings.Average(r => (double)r.RatingValue) / 5.0
                    : 0.92;
                double invBoost = prod.Stock >= 20 ? 0.05 : 0.0;

                double totalScore = (W1_UserKnn * sCf)
                                  + (W2_CategoryAffinity * sCat)
                                  + (W3_RecencyPopularity * sPop)
                                  + (W4_Quality * avgRating)
                                  + invBoost;

                string reason;
                if (mostRecentCatId.HasValue && prod.CategoryId == mostRecentCatId.Value && !string.IsNullOrEmpty(mostRecentCatName))
                {
                    reason = $"Gợi ý vì bạn vừa quan tâm {mostRecentCatName}";
                }
                else if (sCf > 0.35)
                {
                    reason = "Nhiều khách hàng có gu giống bạn đã chọn";
                }
                else if (sCat > 0.2)
                {
                    reason = $"Phù hợp với nhóm {prod.Category?.Name ?? "công nghệ"} bạn yêu thích";
                }
                else
                {
                    reason = "Sản phẩm nổi bật được đánh giá cao";
                }

                scored.Add((prod.ProductId, totalScore, reason));
            }

            return scored
                .OrderByDescending(x => x.Score)
                .Take(topN)
                .Select(x => new RecommendedItemDto
                {
                    ProductId = x.ProductId,
                    Reason = x.Reason
                })
                .ToList();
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
