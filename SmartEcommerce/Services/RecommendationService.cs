using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Net.Http.Json;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Extensions.Caching.Memory;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;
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
        private readonly ILogger<RecommendationService> _logger;
        private readonly string _aiApiBaseUrl;
        private static readonly TimeSpan CacheDuration = TimeSpan.FromMinutes(5);

        public RecommendationService(
            HttpClient httpClient,
            IMemoryCache cache,
            IConfiguration configuration,
            ILogger<RecommendationService> logger)
        {
            _httpClient = httpClient;
            _cache = cache;
            _logger = logger;
            _aiApiBaseUrl = configuration["AiBackend:BaseUrl"] ?? "http://localhost:5000";
            _httpClient.Timeout = TimeSpan.FromMilliseconds(2000); // 2s safety timeout
        }

        public async Task<List<RecommendedItemDto>> GetRecommendedItemsWithReasonAsync(int userId, int topN = 5)
        {
            if (userId <= 0)
            {
                return new List<RecommendedItemDto>();
            }

            string cacheKey = $"rec_user_{userId}";

            // 1. Kiểm tra IMemoryCache trước (0ms nếu user chưa phát sinh tương tác mới)
            if (_cache.TryGetValue(cacheKey, out List<RecommendedItemDto>? cachedItems) && cachedItems != null && cachedItems.Any())
            {
                return cachedItems.Take(topN).ToList();
            }

            // 2. Cache miss hoặc vừa bị xóa sau tương tác mới -> Gọi Python Flask (< 50ms)
            try
            {
                var requestPayload = new RecommendationRequest
                {
                    UserId = userId,
                    TopN = topN
                };

                using var cts = new CancellationTokenSource(TimeSpan.FromMilliseconds(2000));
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
                            var cacheOptions = new MemoryCacheEntryOptions()
                                .SetAbsoluteExpiration(CacheDuration);

                            _cache.Set(cacheKey, items, cacheOptions);
                            return items.Take(topN).ToList();
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                _logger.LogWarning($"AI Recommendation API timed out or unavailable. Returning fallback recommendations. Error: {ex.Message}");
            }

            return new List<RecommendedItemDto>();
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
