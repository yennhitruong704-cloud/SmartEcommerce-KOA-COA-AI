using System;
using System.Threading.Tasks;
using Microsoft.Extensions.Logging;
using SmartEcommerce.Data;
using SmartEcommerce.Models;

namespace SmartEcommerce.Services
{
    public interface IInteractionService
    {
        Task LogInteractionAsync(int userId, int productId, int interactionType, double baselineScore = 1.0);
    }

    public class InteractionService : IInteractionService
    {
        private readonly ApplicationDbContext _context;
        private readonly ILogger<InteractionService> _logger;

        public InteractionService(ApplicationDbContext context, ILogger<InteractionService> logger)
        {
            _context = context;
            _logger = logger;
        }

        public async Task LogInteractionAsync(int userId, int productId, int interactionType, double baselineScore = 1.0)
        {
            try
            {
                if (userId <= 0 || productId <= 0) return;

                // Interaction Types: 1=View (1.0), 2=Cart (3.0), 3=Purchase (5.0), 4=Rating (1.0-5.0)
                if (baselineScore == 1.0)
                {
                    baselineScore = interactionType switch
                    {
                        1 => 1.0,
                        2 => 3.0,
                        3 => 5.0,
                        _ => 1.0
                    };
                }

                var interaction = new UserInteraction
                {
                    UserId = userId,
                    ProductId = productId,
                    InteractionType = interactionType,
                    InteractionScore = baselineScore,
                    CreatedAt = DateTime.UtcNow
                };

                _context.UserInteractions.Add(interaction);
                await _context.SaveChangesAsync();
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, $"Failed to log UserInteraction: UserId={userId}, ProductId={productId}, Type={interactionType}");
            }
        }
    }
}
