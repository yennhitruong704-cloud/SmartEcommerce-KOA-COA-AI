using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.EntityFrameworkCore;
using SmartEcommerce.Data;
using SmartEcommerce.Services;

var builder = WebApplication.CreateBuilder(args);

var dpKeysDir = new DirectoryInfo(Path.Combine(Path.GetTempPath(), "smarttech_dp_keys"));
dpKeysDir.Create();
builder.Services.AddDataProtection()
    .PersistKeysToFileSystem(dpKeysDir);

var customPort = Environment.GetEnvironmentVariable("PORT");
var iisPort = Environment.GetEnvironmentVariable("ASPNETCORE_PORT");
if (!string.IsNullOrWhiteSpace(customPort))
{
    builder.WebHost.UseUrls($"http://0.0.0.0:{customPort}");
}
else if (string.IsNullOrWhiteSpace(iisPort))
{
    builder.WebHost.UseUrls("http://localhost:5001");
}

// Add services to the container.
builder.Services.AddControllersWithViews();

// In-Memory Cache for per-user AI Recommendation caching (5 minutes TTL + event-driven invalidation)
builder.Services.AddMemoryCache();

// Database Context (SQL Server on local Windows, SQLite on Cloud container)
var dbProvider = Environment.GetEnvironmentVariable("DB_PROVIDER") ?? builder.Configuration["DatabaseProvider"] ?? "SqlServer";
if (dbProvider.Equals("Sqlite", StringComparison.OrdinalIgnoreCase))
{
    var sqlitePath = Environment.GetEnvironmentVariable("SQLITE_PATH") ?? "smartecommerce_cloud.db";
    builder.Services.AddDbContext<ApplicationDbContext>(options =>
        options.UseSqlite($"Data Source={sqlitePath}"));
}
else
{
    builder.Services.AddDbContext<ApplicationDbContext>(options =>
        options.UseSqlServer(builder.Configuration.GetConnectionString("DefaultConnection")));
}

// Authentication Cookie setup
builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme)
    .AddCookie(options =>
    {
        options.LoginPath = "/Account/Login";
        options.LogoutPath = "/Account/Logout";
        options.AccessDeniedPath = "/Account/AccessDenied";
        options.ExpireTimeSpan = TimeSpan.FromDays(7);
    });

// Session State
builder.Services.AddSession(options =>
{
    options.IdleTimeout = TimeSpan.FromMinutes(30);
    options.Cookie.HttpOnly = true;
    options.Cookie.IsEssential = true;
});

// Custom Services
builder.Services.AddHttpClient<IRecommendationService, RecommendationService>();
builder.Services.AddScoped<IInteractionService, InteractionService>();

var app = builder.Build();

if (dbProvider.Equals("Sqlite", StringComparison.OrdinalIgnoreCase))
{
    using var scope = app.Services.CreateScope();
    var db = scope.ServiceProvider.GetRequiredService<ApplicationDbContext>();
    db.Database.EnsureCreated();
    CloudDbSeeder.SeedIfEmpty(db);
}

app.UseForwardedHeaders(new ForwardedHeadersOptions
{
    ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto
});

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Home/Error");
}

app.UseStaticFiles();

app.UseRouting();

app.UseAuthentication();
app.UseAuthorization();
app.UseSession();

app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}");

app.Run();
