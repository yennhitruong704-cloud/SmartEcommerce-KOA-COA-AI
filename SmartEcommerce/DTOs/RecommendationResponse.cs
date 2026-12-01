using System.Collections.Generic;
using System.Text.Json.Serialization;
using SmartEcommerce.Models;

namespace SmartEcommerce.DTOs
{
    public class RecommendedItemDto
    {
        [JsonPropertyName("productId")]
        public int ProductId { get; set; }

        [JsonPropertyName("reason")]
        public string Reason { get; set; } = "Sản phẩm nổi bật được đánh giá cao";
    }

    public class RecommendedProductViewModel
    {
        public Product Product { get; set; } = null!;
        public string RecommendReason { get; set; } = "Sản phẩm nổi bật được đánh giá cao";
    }

    public class RecommendationResponse
    {
        [JsonPropertyName("status")]
        public string Status { get; set; } = "success";

        [JsonPropertyName("userId")]
        public int UserId { get; set; }

        [JsonPropertyName("recommendations")]
        public List<RecommendedItemDto> Recommendations { get; set; } = new List<RecommendedItemDto>();

        [JsonPropertyName("recommendedProducts")]
        public List<RecommendedItemDto> RecommendedProducts { get; set; } = new List<RecommendedItemDto>();

        [JsonPropertyName("recommendedProductIds")]
        public List<int> RecommendedProductIds { get; set; } = new List<int>();

        [JsonPropertyName("message")]
        public string Message { get; set; } = string.Empty;
    }
}
