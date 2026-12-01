using System.Text.Json.Serialization;

namespace SmartEcommerce.DTOs
{
    public class RecommendationRequest
    {
        [JsonPropertyName("UserId")]
        public int UserId { get; set; }

        [JsonPropertyName("TopN")]
        public int TopN { get; set; } = 5;
    }
}
