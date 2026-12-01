using System;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace SmartEcommerce.Models
{
    [Table("UserInteractions")]
    public class UserInteraction
    {
        [Key]
        [DatabaseGenerated(DatabaseGeneratedOption.Identity)]
        public long InteractionId { get; set; }

        [Required]
        public int UserId { get; set; }

        [Required]
        public int ProductId { get; set; }

        [Required]
        [Range(1, 4)]
        public int InteractionType { get; set; } // 1: View, 2: Cart, 3: Purchase, 4: Rating

        [Required]
        [Range(0.01, double.MaxValue)]
        public double InteractionScore { get; set; } // Baseline score before KOA+COA weighting

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        // Navigation Properties
        [ForeignKey("UserId")]
        public virtual User User { get; set; } = null!;

        [ForeignKey("ProductId")]
        public virtual Product Product { get; set; } = null!;
    }
}
