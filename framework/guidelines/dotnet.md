# C# Dev Guidelines (.NET / ASP.NET Core)

> **When does Cody load this?** Whenever an approved spec targets a .NET backend service. Assumes **.NET 10 (LTS) and C# 14** — C# 14 is the default language version for `net10.0`, so leave `LangVersion` unset. Use either minimal APIs (default for simple services) or traditional controllers (for complex domains).
>
> **Still on .NET 8?** .NET 8 LTS support ends on 2026-11-10. Move the service to `net10.0` (one `TargetFramework` in `Directory.Build.props`) and pin the .NET 10 SDK in `global.json`. Changes that affect the code below: `BinaryFormatter` always throws from .NET 9 on; the built-in OpenAPI generator (`Microsoft.AspNetCore.OpenApi`) replaced Swashbuckle in the .NET 9+ templates; minimal APIs have built-in DataAnnotations validation (`AddValidation()`); and in .NET 10 the exception-handler middleware no longer logs exceptions that an `IExceptionHandler` handled.

---

## 1. Canonical Folder Structure

```
.
├── global.json                       # pins the .NET 10 SDK
├── Directory.Build.props             # net10.0, analyzers, lock files (all projects)
├── Directory.Packages.props          # Central Package Management: every package version
├── nuget.config                      # package sources + package source mapping
├── .editorconfig                     # style + analyzer severities (G2 `dotnet format`)
└── src/
    ├── Orders.Api/
    │   ├── Program.cs                    # Host builder + middleware
    │   ├── appsettings.json
    │   ├── appsettings.Development.json
    │   ├── Endpoints/                    # Minimal API route groups
    │   │   └── OrderEndpoints.cs
    │   ├── Controllers/                  # (if using controllers)
    │   │   └── OrdersController.cs
    │   ├── ExceptionHandling/
    │   │   └── AppExceptionHandler.cs    # IExceptionHandler → shared error envelope
    │   ├── Middleware/
    │   │   └── CorrelationMiddleware.cs
    │   └── Filters/
    │       └── ValidationFilter.cs
    ├── Orders.Application/
    │   ├── Orders/
    │   │   ├── CreateOrder/
    │   │   │   ├── CreateOrderCommand.cs
    │   │   │   ├── CreateOrderHandler.cs
    │   │   │   └── CreateOrderValidator.cs
    │   │   └── GetOrder/
    │   │       ├── GetOrderQuery.cs
    │   │       └── GetOrderHandler.cs
    │   ├── Common/
    │   │   ├── Interfaces/
    │   │   │   ├── IOrderRepository.cs
    │   │   │   └── IUnitOfWork.cs
    │   │   └── Exceptions/
    │   │       ├── AppException.cs
    │   │       ├── NotFoundException.cs
    │   │       └── ConflictException.cs
    │   └── DependencyInjection.cs
    ├── Orders.Domain/
    │   ├── Entities/
    │   │   ├── Order.cs
    │   │   └── OrderLine.cs
    │   └── Enums/
    │       └── OrderStatus.cs
    ├── Orders.Infrastructure/
    │   ├── Persistence/
    │   │   ├── AppDbContext.cs
    │   │   ├── Configurations/
    │   │   │   ├── OrderConfiguration.cs
    │   │   │   └── OrderLineConfiguration.cs
    │   │   ├── Repositories/
    │   │   │   └── OrderRepository.cs
    │   │   └── Migrations/
    │   └── DependencyInjection.cs
    └── tests/
        ├── Orders.UnitTests/
        │   └── Application/Orders/
        │       └── CreateOrderHandlerTests.cs
        └── Orders.IntegrationTests/
            ├── CustomWebApplicationFactory.cs
            ├── TestAuthHandler.cs
            └── Orders/
                └── CreateOrderTests.cs
```

---

## 2. Recipes

### Recipe: New Endpoint (Minimal API)

```csharp
// Orders.Api/Endpoints/OrderEndpoints.cs
using Orders.Api.Filters;
using Orders.Application.Orders.CreateOrder;
using Orders.Application.Orders.GetOrder;

namespace Orders.Api.Endpoints;

public static class OrderEndpoints
{
    public static RouteGroupBuilder MapOrderEndpoints(this WebApplication app)
    {
        var group = app.MapGroup("/api/v1/orders")
            .WithTags("Orders")
            .RequireAuthorization();

        group.MapPost("", async (CreateOrderCommand command, CreateOrderHandler handler, CancellationToken ct) =>
        {
            var result = await handler.HandleAsync(command, ct);
            return Results.Created($"/api/v1/orders/{result.Id}", result);
        })
        .AddEndpointFilter<ValidationFilter<CreateOrderCommand>>()   // runs CreateOrderValidator first
        .WithName("CreateOrder")
        .Produces<OrderResponse>(StatusCodes.Status201Created)
        .ProducesValidationProblem()
        .WithSummary("Create a new order");

        group.MapGet("/{orderId:guid}", async (Guid orderId, GetOrderHandler handler, CancellationToken ct) =>
        {
            var result = await handler.HandleAsync(new GetOrderQuery(orderId), ct);
            return Results.Ok(result);
        })
        .WithName("GetOrder")
        .Produces<OrderResponse>()
        .ProducesProblem(StatusCodes.Status404NotFound);

        return group;
    }
}
```

```csharp
// Orders.Api/Program.cs
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authorization;
using Orders.Api.Endpoints;
using Orders.Api.ExceptionHandling;
using Orders.Api.Middleware;
using Orders.Application;
using Orders.Infrastructure;
using Serilog;

var builder = WebApplication.CreateBuilder(args);

builder.Host.UseSerilog((context, config) =>
    config.ReadFrom.Configuration(context.Configuration));

builder.Services.AddApplication();
builder.Services.AddInfrastructure(builder.Configuration);

// Built-in OpenAPI document (Microsoft.AspNetCore.OpenApi) — see "OpenAPI Alignment"
builder.Services.AddOpenApi();

// Every 4xx/5xx is RFC 9457 problem details carrying the shared envelope (Recipe: Error Handling)
builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = ctx =>
    {
        ctx.ProblemDetails.Instance ??= ctx.HttpContext.Request.Path;
        ctx.ProblemDetails.Extensions["correlation_id"] =
            ctx.HttpContext.Items[CorrelationMiddleware.ItemKey];
    });
builder.Services.AddExceptionHandler<AppExceptionHandler>();

// OAuth2/OIDC resource server: the IdP issues tokens; the API validates them against the
// IdP's discovery metadata (issuer, signing keys). See "Authentication & token validation".
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.Authority = builder.Configuration["Auth:Authority"];
        options.Audience = builder.Configuration["Auth:Audience"];
    });

// Deny by default: an endpoint without its own policy still requires an authenticated caller
builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build());

var app = builder.Build();

app.UseMiddleware<CorrelationMiddleware>();   // first, so every log line and error carries the id
app.UseExceptionHandler();                    // invokes AppExceptionHandler, writes problem details
app.UseStatusCodePages();                     // problem details for empty 4xx/5xx (404, 405, …)
if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}
app.UseHttpsRedirection();
app.UseAuthentication();
app.UseAuthorization();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();                         // /openapi/v1.json — not exposed outside Development
}
app.MapOrderEndpoints();

app.Run();
```

### Recipe: New Endpoint (Controller approach)

```csharp
// Orders.Api/Controllers/OrdersController.cs
using Microsoft.AspNetCore.Mvc;
using Orders.Application.Orders.CreateOrder;
using Orders.Application.Orders.GetOrder;

namespace Orders.Api.Controllers;

[ApiController]
[Route("api/v1/[controller]")]
public class OrdersController : ControllerBase
{
    private readonly CreateOrderHandler _createOrder;
    private readonly GetOrderHandler _getOrder;

    public OrdersController(CreateOrderHandler createOrder, GetOrderHandler getOrder)
    {
        _createOrder = createOrder;
        _getOrder = getOrder;
    }

    [HttpPost]
    [ProducesResponseType<OrderResponse>(StatusCodes.Status201Created)]
    [ProducesResponseType<ProblemDetails>(StatusCodes.Status409Conflict)]
    public async Task<IActionResult> Create([FromBody] CreateOrderCommand command, CancellationToken ct)
    {
        var result = await _createOrder.HandleAsync(command, ct);
        return CreatedAtAction(nameof(GetById), new { orderId = result.Id }, result);
    }

    [HttpGet("{orderId:guid}")]
    [ProducesResponseType<OrderResponse>(StatusCodes.Status200OK)]
    [ProducesResponseType<ProblemDetails>(StatusCodes.Status404NotFound)]
    public async Task<IActionResult> GetById(Guid orderId, CancellationToken ct)
    {
        var result = await _getOrder.HandleAsync(new GetOrderQuery(orderId), ct);
        return Ok(result);
    }
}
```

Controllers need `builder.Services.AddControllers()` and `app.MapControllers()` in `Program.cs`; the
authentication, authorization, problem-details and exception-handler setup above is the same.

---

### Recipe: New Service / Domain Logic

One **handler class per use case**, registered in DI and injected where it is used — the structure
the pack used to get from MediatR, without the library. **Do not add MediatR (or AutoMapper) to a new
project**: both moved to a dual licence from MediatR 13 / AutoMapper 15 (July 2025) — production use
by an organisation above $5M annual revenue needs a paid annual licence (the free Community edition
covers only smaller organisations, non-production and education) — and nothing here needs them — validation runs in an endpoint filter (or
`AddValidation()` / `[ApiController]`), and cross-cutting concerns (logging, timing, transactions) belong
in endpoint filters or middleware. A project that already depends on MediatR records one path in an ADR:
stay on the last open-source version while it migrates (no further fixes), buy the licence, or replace
it with plain handlers feature by feature.

```csharp
// Orders.Application/Orders/CreateOrder/CreateOrderCommand.cs
namespace Orders.Application.Orders.CreateOrder;

public record CreateOrderCommand(
    Guid CustomerId,
    List<OrderLineDto> Lines
);

public record OrderLineDto(Guid ProductId, int Quantity, decimal UnitPrice);

public record OrderResponse(
    Guid Id,
    Guid CustomerId,
    decimal Total,
    string Status,
    DateTime CreatedAt
);
```

```csharp
// Orders.Application/Orders/CreateOrder/CreateOrderHandler.cs
using Orders.Application.Common.Exceptions;
using Orders.Application.Common.Interfaces;
using Orders.Domain.Entities;

namespace Orders.Application.Orders.CreateOrder;

public sealed class CreateOrderHandler
{
    private readonly IOrderRepository _repository;
    private readonly IUnitOfWork _unitOfWork;
    private readonly ILogger<CreateOrderHandler> _logger;

    public CreateOrderHandler(
        IOrderRepository repository,
        IUnitOfWork unitOfWork,
        ILogger<CreateOrderHandler> logger)
    {
        _repository = repository;
        _unitOfWork = unitOfWork;
        _logger = logger;
    }

    public async Task<OrderResponse> HandleAsync(
        CreateOrderCommand request, CancellationToken ct)
    {
        _logger.LogInformation("Creating order for customer {CustomerId}", request.CustomerId);

        var order = Order.Create(request.CustomerId);
        foreach (var line in request.Lines)
        {
            order.AddLine(line.ProductId, line.Quantity, line.UnitPrice);
        }

        if (!await _repository.HasStockAsync(order.Lines, ct))
        {
            throw new ConflictException("Insufficient stock for one or more products");
        }

        _repository.Add(order);
        await _unitOfWork.SaveChangesAsync(ct);

        _logger.LogInformation("Order {OrderId} created", order.Id);

        return new OrderResponse(
            order.Id, order.CustomerId, order.Total,
            order.Status.ToString(), order.CreatedAt);
    }
}
```

```csharp
// Orders.Application/Orders/CreateOrder/CreateOrderValidator.cs
using FluentValidation;

namespace Orders.Application.Orders.CreateOrder;

public class CreateOrderValidator : AbstractValidator<CreateOrderCommand>
{
    public CreateOrderValidator()
    {
        RuleFor(x => x.CustomerId).NotEmpty();
        RuleFor(x => x.Lines).NotEmpty();
        RuleForEach(x => x.Lines).ChildRules(line =>
        {
            line.RuleFor(l => l.ProductId).NotEmpty();
            line.RuleFor(l => l.Quantity).GreaterThan(0).LessThanOrEqualTo(1000);
            line.RuleFor(l => l.UnitPrice).GreaterThanOrEqualTo(0);
        });
    }
}
```

```csharp
// Orders.Api/Filters/ValidationFilter.cs — runs the FluentValidation validator for T before the handler
using FluentValidation;

namespace Orders.Api.Filters;

public sealed class ValidationFilter<T>(IValidator<T> validator) : IEndpointFilter
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context,
                                                EndpointFilterDelegate next)
    {
        var argument = context.Arguments.OfType<T>().FirstOrDefault();
        if (argument is null)
            return Results.Problem(statusCode: StatusCodes.Status400BadRequest, title: "Missing request body");

        var result = await validator.ValidateAsync(argument, context.HttpContext.RequestAborted);
        return result.IsValid
            ? await next(context)
            : Results.ValidationProblem(result.ToDictionary());    // 400 problem details, field errors
    }
}
```

```csharp
// Orders.Application/DependencyInjection.cs
using FluentValidation;
using Orders.Application.Orders.CreateOrder;
using Orders.Application.Orders.GetOrder;

namespace Orders.Application;

public static class DependencyInjection
{
    public static IServiceCollection AddApplication(this IServiceCollection services)
    {
        services.AddScoped<CreateOrderHandler>();     // one line per use case — explicit, searchable
        services.AddScoped<GetOrderHandler>();
        services.AddValidatorsFromAssemblyContaining<CreateOrderValidator>();   // FluentValidation DI package
        return services;
    }
}
```

Controllers validate the FluentValidation rules the same way by calling the validator in the action
(or a shared action filter); `[ApiController]` only runs DataAnnotations automatically.

---

### Recipe: New Data Model / Entity

```csharp
// Orders.Domain/Entities/Order.cs
namespace Orders.Domain.Entities;

public class Order
{
    public Guid Id { get; private set; }
    public Guid CustomerId { get; private set; }
    public OrderStatus Status { get; private set; }
    public DateTime CreatedAt { get; private set; }

    private readonly List<OrderLine> _lines = [];
    public IReadOnlyList<OrderLine> Lines => _lines.AsReadOnly();

    public decimal Total => _lines.Sum(l => l.Subtotal);

    private Order() { } // EF Core

    public static Order Create(Guid customerId)
    {
        return new Order
        {
            Id = Guid.NewGuid(),
            CustomerId = customerId,
            Status = OrderStatus.Pending,
            CreatedAt = DateTime.UtcNow
        };
    }

    public void AddLine(Guid productId, int quantity, decimal unitPrice)
    {
        _lines.Add(new OrderLine(Id, productId, quantity, unitPrice));
    }
}
```

```csharp
// Orders.Infrastructure/Persistence/Configurations/OrderConfiguration.cs
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;
using Orders.Domain.Entities;

namespace Orders.Infrastructure.Persistence.Configurations;

public class OrderConfiguration : IEntityTypeConfiguration<Order>
{
    public void Configure(EntityTypeBuilder<Order> builder)
    {
        builder.ToTable("orders");
        builder.HasKey(o => o.Id);
        builder.Property(o => o.CustomerId).IsRequired();
        builder.Property(o => o.Status)
            .HasConversion<string>()
            .HasMaxLength(32);
        builder.HasIndex(o => o.CustomerId);

        builder.HasMany(o => o.Lines)
            .WithOne()
            .HasForeignKey(l => l.OrderId)
            .OnDelete(DeleteBehavior.Cascade);

        builder.Navigation(o => o.Lines).AutoInclude();
    }
}
```

**EF Core migration command** (EF Core 10 — keep the `dotnet-ef` tool version in step with the EF Core packages):

```bash
dotnet ef migrations add CreateOrders --project src/Orders.Infrastructure --startup-project src/Orders.Api
dotnet ef database update --project src/Orders.Infrastructure --startup-project src/Orders.Api
```

---

### Recipe: Error Handling

Every 4xx/5xx is an RFC 9457 problem-details body carrying the pack's shared error envelope
(`patterns/operational-excellence.md` → "Shared Error Model"): a stable `error_code`, the
`correlation_id`, and `errors` for validation failures. Use the built-in pieces — `AddProblemDetails`
(writer + `CustomizeProblemDetails`, see `Program.cs`), an `IExceptionHandler`, and
`UseExceptionHandler()` — not a hand-written try/catch middleware. Unexpected exceptions become a
generic 500: logged with the stack trace, never echoed to the client.

```csharp
// Orders.Application/Common/Exceptions/AppException.cs
namespace Orders.Application.Common.Exceptions;

public abstract class AppException : Exception
{
    public int StatusCode { get; }
    public string ErrorCode { get; }

    protected AppException(string message, int statusCode, string errorCode)
        : base(message)
    {
        StatusCode = statusCode;
        ErrorCode = errorCode;
    }
}

public class NotFoundException : AppException
{
    public NotFoundException(string resource, Guid id)
        : base($"{resource} with id {id} not found", 404, "NOT_FOUND") { }
}

public class ConflictException : AppException
{
    public ConflictException(string message)
        : base(message, 409, "CONFLICT") { }
}
```

```csharp
// Orders.Api/ExceptionHandling/AppExceptionHandler.cs
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;
using Orders.Application.Common.Exceptions;

namespace Orders.Api.ExceptionHandling;

public sealed class AppExceptionHandler(
    IProblemDetailsService problemDetails,
    ILogger<AppExceptionHandler> logger) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(
        HttpContext context, Exception exception, CancellationToken ct)
    {
        var (status, errorCode, detail) = exception switch
        {
            AppException app => (app.StatusCode, app.ErrorCode, app.Message),
            _ => (StatusCodes.Status500InternalServerError, "INTERNAL_ERROR",
                  "An unexpected error occurred")          // never the exception text
        };

        // .NET 10: when a handler returns true the middleware no longer logs the exception — log here.
        if (status >= 500)
            logger.LogError(exception, "Unhandled exception");
        else
            logger.LogWarning("Application error {ErrorCode}", errorCode);

        context.Response.StatusCode = status;
        return await problemDetails.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = context,
            ProblemDetails = new ProblemDetails
            {
                Status = status,
                Detail = detail,
                Extensions = { ["error_code"] = errorCode }
            }
        });
    }
}
```

`CustomizeProblemDetails` (in `Program.cs`) adds `instance` and `correlation_id` to every problem
body the framework writes — this handler's, `UseStatusCodePages`', and validation failures'.

---

### Recipe: Logging

```json
// appsettings.json (Serilog configuration)
{
  "Serilog": {
    "Using": ["Serilog.Sinks.Console", "Serilog.Sinks.Seq"],
    "MinimumLevel": {
      "Default": "Information",
      "Override": {
        "Microsoft.AspNetCore": "Warning",
        "Microsoft.AspNetCore.Authentication": "Information",
        "Microsoft.EntityFrameworkCore": "Warning"
      }
    },
    "WriteTo": [
      { "Name": "Console", "Args": { "formatter": "Serilog.Formatting.Compact.CompactJsonFormatter, Serilog.Formatting.Compact" } }
    ],
    "Enrich": ["FromLogContext", "WithMachineName", "WithThreadId"]
  }
}
```

`Microsoft.AspNetCore.Authentication` stays at `Information` so rejected tokens are recorded (a
security event); the JSON formatter escapes CR/LF in property values, so a logged value can't forge
a log line.

```csharp
// Orders.Api/Middleware/CorrelationMiddleware.cs
using System.Text.RegularExpressions;
using Serilog.Context;

namespace Orders.Api.Middleware;

public sealed partial class CorrelationMiddleware(RequestDelegate next)
{
    public const string Header = "X-Correlation-ID";
    public const string ItemKey = "CorrelationId";

    public async Task InvokeAsync(HttpContext context)
    {
        // The inbound header is untrusted: accept a short, safe token or mint a new id
        var inbound = context.Request.Headers[Header].ToString();
        var correlationId = SafeId().IsMatch(inbound) ? inbound : Guid.NewGuid().ToString();

        context.Items[ItemKey] = correlationId;
        context.Response.Headers[Header] = correlationId;

        using (LogContext.PushProperty("CorrelationId", correlationId))
        {
            await next(context);
        }
    }

    [GeneratedRegex("^[A-Za-z0-9-]{1,64}$", RegexOptions.None, matchTimeoutMilliseconds: 100)]
    private static partial Regex SafeId();
}
```

---

### Recipe: Configuration

```csharp
// Orders.Api/Configuration/DatabaseOptions.cs
using System.ComponentModel.DataAnnotations;

namespace Orders.Api.Configuration;

public class DatabaseOptions
{
    public const string Section = "Database";

    [Required]
    public string ConnectionString { get; init; } = "";

    [Range(1, 100)]
    public int MaxPoolSize { get; init; } = 20;

    public int CommandTimeoutSeconds { get; init; } = 30;
}
```

```csharp
// Registration in Program.cs
builder.Services
    .AddOptionsWithValidateOnStart<DatabaseOptions>()
    .BindConfiguration(DatabaseOptions.Section)
    .ValidateDataAnnotations();
```

```json
// appsettings.json — non-secret settings only
{
  "Database": {
    // No connection string here. It comes from Key Vault (deployed), `dotnet user-secrets` (local),
    // or the Database__ConnectionString environment variable. Prefer a passwordless managed-identity
    // connection where the database supports it. [Required] fails startup if it is missing.
    "MaxPoolSize": 20,
    "CommandTimeoutSeconds": 30
  },
  "Auth": {
    "Authority": "https://login.example.com/<tenant>/v2.0",
    "Audience": "api://orders"
  }
}
```

`Auth:Authority` and `Auth:Audience` are public identifiers of the IdP and of this API, not
secrets. The API never holds a token-signing key: it validates the IdP's tokens with the public keys
published at the Authority's discovery endpoint (`Program.cs`; "Authentication & token validation").

---

### Recipe: Testing

**Unit test with xUnit v3 + NSubstitute:**

```csharp
// tests/Orders.UnitTests/Application/Orders/CreateOrderHandlerTests.cs
using NSubstitute;
using Orders.Application.Common.Exceptions;
using Orders.Application.Common.Interfaces;
using Orders.Application.Orders.CreateOrder;
using Orders.Domain.Entities;
using Microsoft.Extensions.Logging;

namespace Orders.UnitTests.Application.Orders;

public class CreateOrderHandlerTests
{
    private readonly IOrderRepository _repository = Substitute.For<IOrderRepository>();
    private readonly IUnitOfWork _unitOfWork = Substitute.For<IUnitOfWork>();
    private readonly ILogger<CreateOrderHandler> _logger = Substitute.For<ILogger<CreateOrderHandler>>();
    private readonly CreateOrderHandler _handler;

    public CreateOrderHandlerTests()
    {
        _handler = new CreateOrderHandler(_repository, _unitOfWork, _logger);
    }

    [Fact]
    public async Task Handle_InsufficientStock_ThrowsConflict()
    {
        _repository.HasStockAsync(Arg.Any<IReadOnlyList<OrderLine>>(), Arg.Any<CancellationToken>())
            .Returns(false);

        var command = new CreateOrderCommand(
            Guid.NewGuid(),
            [new OrderLineDto(Guid.NewGuid(), 5, 9.99m)]);

        await Assert.ThrowsAsync<ConflictException>(
            () => _handler.HandleAsync(command, CancellationToken.None));
    }

    [Fact]
    public async Task Handle_ValidOrder_SavesAndReturns()
    {
        _repository.HasStockAsync(Arg.Any<IReadOnlyList<OrderLine>>(), Arg.Any<CancellationToken>())
            .Returns(true);

        var command = new CreateOrderCommand(
            Guid.NewGuid(),
            [new OrderLineDto(Guid.NewGuid(), 2, 19.99m)]);

        var result = await _handler.HandleAsync(command, CancellationToken.None);

        Assert.Equal("Pending", result.Status);
        Assert.Equal(39.98m, result.Total);
        _repository.Received(1).Add(Arg.Any<Order>());
        await _unitOfWork.Received(1).SaveChangesAsync(Arg.Any<CancellationToken>());
    }
}
```

**Integration test with WebApplicationFactory + Testcontainers** (xUnit v3: `IAsyncLifetime`
methods return `ValueTask`, and `DisposeAsync` comes from `IAsyncDisposable` — override the
factory's):

```csharp
// tests/Orders.IntegrationTests/CustomWebApplicationFactory.cs
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Testcontainers.PostgreSql;

namespace Orders.IntegrationTests;

public class CustomWebApplicationFactory : WebApplicationFactory<Program>, IAsyncLifetime
{
    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder()
        .WithImage("postgres:16-alpine")
        .Build();

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseSetting("Database:ConnectionString", _postgres.GetConnectionString());

        // The API is deny-by-default; tests authenticate through a test-only scheme instead of
        // weakening the app's JWT validation.
        builder.ConfigureTestServices(services =>
            services.AddAuthentication(TestAuthHandler.Scheme)
                .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>(TestAuthHandler.Scheme, _ => { }));
    }

    public async ValueTask InitializeAsync() => await _postgres.StartAsync();

    public override async ValueTask DisposeAsync()
    {
        await _postgres.DisposeAsync();
        await base.DisposeAsync();
    }
}

// tests/Orders.IntegrationTests/TestAuthHandler.cs — test project only, never in the app
using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace Orders.IntegrationTests;

public sealed class TestAuthHandler(
    IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger, UrlEncoder encoder)
    : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    public const string Scheme = "Test";

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        var identity = new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "test-user")], Scheme);
        return Task.FromResult(AuthenticateResult.Success(
            new AuthenticationTicket(new ClaimsPrincipal(identity), Scheme)));
    }
}

// tests/Orders.IntegrationTests/Orders/CreateOrderTests.cs
using System.Net;
using System.Net.Http.Json;
using Orders.Application.Orders.CreateOrder;

namespace Orders.IntegrationTests.Orders;

public class CreateOrderTests : IClassFixture<CustomWebApplicationFactory>
{
    private readonly HttpClient _client;

    public CreateOrderTests(CustomWebApplicationFactory factory)
    {
        _client = factory.CreateClient();
    }

    [Fact]
    public async Task CreateOrder_ReturnsCreated()
    {
        var command = new CreateOrderCommand(
            Guid.NewGuid(),
            [new OrderLineDto(Guid.NewGuid(), 2, 19.99m)]);

        var response = await _client.PostAsJsonAsync("/api/v1/orders", command);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var order = await response.Content.ReadFromJsonAsync<OrderResponse>();
        Assert.NotNull(order);
        Assert.Equal("Pending", order.Status);
    }
}
```

---

## Security-sensitive patterns

Write these idioms correctly the first time — insecure versions of them are among the most common (and most damaging) defects in ASP.NET Core services. These are the *write-it-right-the-first-time* counterpart to the review-time checks in the `sdlc-review-security` skill (OWASP/CWE) — same CWE vocabulary, no duplication: this section says how to write it, that skill says how to find it when it wasn't.

### Secure coding approach

**Baseline.** Build to **OWASP ASVS 5.0 Level 2** by default — **Level 3** when the project records
`asvs_level: L3` in `agent.md §12.5` — plus whatever the Story spec's `security` block adds (data
classification, required scopes/roles, threat notes). Name risks with **OWASP Top 10 2025** and the
**OWASP API Security Top 10 2023**, the same categories the `sdlc-review-security` skill walks.

**Principles**

1. **Validate at the boundary; deny by default.** Bind requests to typed DTOs, validate them before
   the handler runs, use allowlists (hosts, file types, sort fields) rather than denylists, and set an
   authorization fallback policy so a new endpoint is never public by accident.
2. **Use ASP.NET Core's security features; don't hand-roll them.** Authentication handlers,
   authorization policies, antiforgery, CORS, Data Protection, the rate limiter, problem details —
   each replaces code that is easy to get subtly wrong.
3. **Never own crypto or tokens.** The IdP issues and signs tokens; the API only validates them. No
   home-made token formats, no custom crypto, no password table when the IdP can authenticate users.
4. **Least privilege.** Managed identity with narrowly scoped roles for the database, Key Vault and
   storage; a database user that can't run DDL; a named policy per sensitive operation.
5. **Fail closed.** A failed validation, authorization or dependency call denies the request; options
   are validated at startup (`ValidateOnStart`); no catch-all that logs and carries on.
6. **Secrets come from Key Vault / a secret store at runtime** — never from source, `appsettings*.json`,
   container images, or pipeline YAML (gitleaks blocks them at G1).
7. **Log security events, never secrets or PII.** Authentication failures, authorization denials,
   validation and rate-limit rejections, with the `correlation_id` — never tokens, passwords,
   connection strings or personal data.

**Concern → use this (ASP.NET Core / .NET built-in)**

| Concern | Use this |
|---|---|
| API authentication | `AddAuthentication().AddJwtBearer()` with `Authority` + `Audience` from the IdP (OIDC discovery) |
| Authorization | `AddAuthorizationBuilder()` named policies + `SetFallbackPolicy(...RequireAuthenticatedUser())`; `RequireAuthorization("policy")`; owner filter in the query |
| Input validation | `[ApiController]` model validation (controllers); `builder.Services.AddValidation()` (minimal APIs, .NET 10); FluentValidation where the project already uses it |
| Data access | EF Core LINQ, or `FromSql` / `ExecuteSql` with an interpolated string (parameterized) |
| Output encoding | Razor's automatic encoding; `HtmlEncoder` / `JavaScriptEncoder` / `UrlEncoder` (`System.Text.Encodings.Web`) elsewhere |
| Password hashing | The IdP; otherwise ASP.NET Core Identity `PasswordHasher<TUser>` |
| Encryption of data | `AesGcm` with keys held in Key Vault / KMS (envelope encryption) |
| Protecting app-issued cookies / tokens | ASP.NET Core Data Protection (`IDataProtectionProvider.CreateProtector`) |
| Random secrets, ids, codes | `RandomNumberGenerator.GetBytes` / `GetInt32` |
| Comparing secrets / MACs | `CryptographicOperations.FixedTimeEquals` |
| Secrets | Key Vault configuration provider (`AddAzureKeyVault`) + managed identity; `dotnet user-secrets` locally |
| CSRF (cookie auth only) | `AddAntiforgery()` + `UseAntiforgery()` |
| CORS | `AddCors` named policy with explicit origins + `RequireCors` |
| Abuse / resource limits | `AddRateLimiter` + `UseRateLimiter` + `RequireRateLimiting`; Kestrel `Limits.MaxRequestBodySize` |
| Errors | `AddProblemDetails` + `IExceptionHandler` + `UseExceptionHandler` |
| Transport | `UseHttpsRedirection`, `UseHsts` |
| Outbound HTTP | `IHttpClientFactory` + `SocketsHttpHandler` (timeouts, `ConnectCallback`, redirects off) |
| Serialization | `System.Text.Json`; polymorphism only through `[JsonDerivedType]` |
| XML | `XmlReader` with the default `DtdProcessing.Prohibit` |
| Regex on untrusted input | `[GeneratedRegex(..., matchTimeoutMilliseconds)]` or `RegexOptions.NonBacktracking` |

**What the gates catch for .NET — and what only review catches**

| Gate | Tool | What it catches for .NET |
|---|---|---|
| G1 | gitleaks | Committed secrets: keys, tokens, connection strings with passwords |
| G1 | `unit_tests_dotnet` (`dotnet test` builds every project) | .NET security analyzers set to `error` in `.editorconfig` fail the build — the reliable home of the CA rules below |
| G2 | `lint_dotnet` — `dotnet format --verify-no-changes` | Formatting, code style and analyzer diagnostics at the `.editorconfig` severities, on changed files. It fails only on what `dotnet format` can rewrite, and most CA security rules have no code fix — so don't rely on G2 alone for them |
| G3-Static | Opengrep | SAST: FP-05 (hard-coded URLs, ports, secrets, environment names), FP-10 (SQL built by string concatenation), common injection sinks |
| G3-Static | osv-scanner | Known-vulnerable NuGet packages (it reads `packages.lock.json`) and licences |
| G3-Static (optional) | OWASP Dependency-Check | A second SCA opinion for .NET, when the project wires it (`TOOLING-BOM.md` §4.3) |
| G3-Deploy | ZAP | DAST against staging: missing headers, CORS and cookie misconfiguration, some injection |
| Review only | the `sdlc-review-security` skill | Access control (IDOR, the right policy on the right endpoint), business logic, SSRF intent (which hosts and why), crypto and algorithm choices, data exposure, whether limits fit the endpoint |

Turn the built-in .NET security analyzers on for every project and raise the must-never-ship rules
to `error`, so G1's build fails on them (G2's `dotnet format` reads the same `.editorconfig`
severities, but fails only where it has a fix):

```xml
<!-- Directory.Build.props -->
<Project>
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <AnalysisModeSecurity>All</AnalysisModeSecurity>        <!-- every CA security rule on (as warnings) -->
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
</Project>
```

```ini
# .editorconfig
[*.cs]
dotnet_diagnostic.CA2100.severity = error   # Review SQL queries for security vulnerabilities
dotnet_diagnostic.CA2300.severity = error   # Do not use insecure deserializer BinaryFormatter
dotnet_diagnostic.CA2326.severity = error   # Do not use TypeNameHandling values other than None
dotnet_diagnostic.CA2327.severity = error   # Do not use insecure JsonSerializerSettings
dotnet_diagnostic.CA3075.severity = error   # Insecure DTD processing
dotnet_diagnostic.CA5350.severity = error   # Do not use weak cryptographic algorithms
dotnet_diagnostic.CA5351.severity = error   # Do not use broken cryptographic algorithms
dotnet_diagnostic.CA5358.severity = error   # Do not use unsafe cipher modes
dotnet_diagnostic.CA5359.severity = error   # Do not disable certificate validation
dotnet_diagnostic.CA5394.severity = error   # Do not use insecure randomness (suppress with a reason where it isn't security-relevant — FP-09)
dotnet_diagnostic.CA5404.severity = error   # Do not disable token validation checks
```

**References:** OWASP ASVS 5.0 · OWASP Cheat Sheet Series (".NET Security Cheat Sheet") · Microsoft
Learn, "Secure coding guidelines for .NET" and the ASP.NET Core security documentation.

### SQL / query injection

Never build SQL by string interpolation. Use parameterized queries or EF Core LINQ so user data is always bound, never concatenated. `FromSqlRaw` with an interpolated string is unsafe — use `FromSql` (interpolated, auto-parameterized) or explicit parameters. The same applies to `ExecuteSqlRaw` vs `ExecuteSql`.

```csharp
// Wrong — user input concatenated into SQL
db.Orders.FromSqlRaw($"SELECT * FROM Orders WHERE Email = '{email}'");

// Correct — LINQ (parameterized) or FromSql with bound parameters
var order = await db.Orders.FirstOrDefaultAsync(o => o.Email == email);
db.Orders.FromSql($"SELECT * FROM Orders WHERE Email = {email}");
```

**CWE:** CWE-89

### OS command injection

Never concatenate untrusted input into a command string. Pass arguments as a list via `ProcessStartInfo.ArgumentList` so the OS never re-parses the input as shell syntax.

```csharp
// Wrong — attacker-controlled input parsed by the shell
Process.Start("cmd.exe", $"/c convert {filename} out.png");

// Correct — argument list, no shell interpretation
var psi = new ProcessStartInfo("convert") { UseShellExecute = false };
psi.ArgumentList.Add(filename);
psi.ArgumentList.Add("out.png");
Process.Start(psi);
```

**CWE:** CWE-78

### Broken access control / IDOR

Require authorization and scope every resource lookup to the authenticated caller. An id from the request is not proof of ownership — filter by owner, don't just fetch by id.

```csharp
// Wrong — any authenticated user can read any order
var order = await db.Orders.FindAsync(orderId);

// Correct — [Authorize] + lookup constrained to the caller
[Authorize]
public async Task<IActionResult> GetById(Guid orderId)
{
    var ownerId = User.FindFirstValue(ClaimTypes.NameIdentifier);
    var order = await db.Orders.FirstOrDefaultAsync(
        o => o.Id == orderId && o.OwnerId == ownerId);
    return order is null ? NotFound() : Ok(order);
}
```

**CWE:** CWE-639, CWE-862

### Secrets handling

Never hard-code keys, passwords, or connection strings, and never put them in `appsettings*.json`. Read them from a secret store (e.g. Azure Key Vault wired in as a configuration provider, authenticated with managed identity) at runtime; use `dotnet user-secrets` on a developer machine.

```csharp
// Wrong — secret baked into source
const string ApiKey = "sk_live_51H8x…";

// Correct — from configuration / secret store (Key Vault via config provider)
builder.Configuration.AddAzureKeyVault(vaultUri, credential);   // credential: managed identity in Azure
var apiKey = builder.Configuration["Payments:ApiKey"];
```

**CWE:** CWE-798

### Insecure deserialization

Never deserialize untrusted data with a serializer that lets the payload choose the type. `BinaryFormatter` throws on every call from .NET 9 on — remove it rather than reviving it through the unsupported compatibility package, and avoid its relatives (`SoapFormatter`, `NetDataContractSerializer`, `LosFormatter`, `ObjectStateFormatter`). The common modern gadget risk is Newtonsoft.Json with `TypeNameHandling` set to anything but `None` on untrusted input: the `$type` in the payload picks the class to instantiate. Use `System.Text.Json` into known types; if you need polymorphism, allowlist the subtypes with `[JsonDerivedType]` so nothing else can be created.

```csharp
// Wrong — the payload chooses the type (gadget chains → code execution)
var settings = new JsonSerializerSettings { TypeNameHandling = TypeNameHandling.Auto };
var message = JsonConvert.DeserializeObject<Message>(body, settings);
var obj = new BinaryFormatter().Deserialize(stream);          // throws since .NET 9 — delete it

// Correct — System.Text.Json into a known type; polymorphism only through an allowlist
var order = JsonSerializer.Deserialize<OrderDto>(json);

[JsonPolymorphic(TypeDiscriminatorPropertyName = "kind")]
[JsonDerivedType(typeof(CardPayment), "card")]
[JsonDerivedType(typeof(BankTransfer), "bank")]
public abstract record Payment;                               // any other "kind" is rejected

var payment = JsonSerializer.Deserialize<Payment>(json);
```

**CWE:** CWE-502

### SSRF

Any URL supplied by the caller and fetched server-side must be checked against an allowlist of schemes and hosts — and the check must hold for the request actually sent. `HttpClient` follows redirects by default, so an allowed host can bounce the request to `http://169.254.169.254/`; and a hostname that passed the allowlist can resolve to a private address (or re-resolve to one: DNS rebinding). So: turn redirects off (or re-validate every hop), validate the **resolved** address when the connection is made with `SocketsHttpHandler.ConnectCallback` (reject loopback, private, link-local and the cloud metadata address), and set timeouts.

```csharp
// Wrong — host checked once, then redirects and DNS decide where the request really goes
if (AllowedHosts.Contains(new Uri(userUrl).Host))
{
    var resp = await httpClient.GetAsync(userUrl);
}

// Correct — 1. allowlist scheme + host
if (!Uri.TryCreate(userUrl, UriKind.Absolute, out var uri)
    || uri.Scheme != Uri.UriSchemeHttps
    || !AllowedHosts.Contains(uri.Host))
{
    return Results.BadRequest("URL not permitted");
}
var resp = await httpClientFactory.CreateClient("user-urls").GetAsync(uri, ct);

// 2. Program.cs — the client for user-supplied URLs: no redirects, address checked at connect time
builder.Services.AddHttpClient("user-urls", c => c.Timeout = TimeSpan.FromSeconds(10))
    .ConfigurePrimaryHttpMessageHandler(() => new SocketsHttpHandler
    {
        AllowAutoRedirect = false,
        ConnectTimeout = TimeSpan.FromSeconds(5),
        UseProxy = false,                     // with a proxy the callback sees the proxy, not the target
        ConnectCallback = SsrfGuard.ConnectAsync,
    });

// 3. SsrfGuard.cs — dial only addresses outside the blocked ranges
using System.Net;
using System.Net.Sockets;
using IPNetwork = System.Net.IPNetwork;       // .NET 8+ (not the obsolete HttpOverrides type)

public static class SsrfGuard
{
    private static readonly IPNetwork[] Blocked =
    [
        IPNetwork.Parse("0.0.0.0/8"), IPNetwork.Parse("10.0.0.0/8"), IPNetwork.Parse("100.64.0.0/10"),
        IPNetwork.Parse("127.0.0.0/8"), IPNetwork.Parse("169.254.0.0/16"),   // link-local incl. 169.254.169.254
        IPNetwork.Parse("172.16.0.0/12"), IPNetwork.Parse("192.168.0.0/16"),
        IPNetwork.Parse("::1/128"), IPNetwork.Parse("fc00::/7"), IPNetwork.Parse("fe80::/10"),
    ];

    public static async ValueTask<Stream> ConnectAsync(SocketsHttpConnectionContext ctx, CancellationToken ct)
    {
        var addresses = (await Dns.GetHostAddressesAsync(ctx.DnsEndPoint.Host, ct))
            .Select(a => a.IsIPv4MappedToIPv6 ? a.MapToIPv4() : a)
            .ToArray();
        if (addresses.Length == 0 || addresses.Any(a => Blocked.Any(n => n.Contains(a))))
        {
            throw new HttpRequestException("Destination address not permitted");
        }

        var socket = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true };
        try
        {
            await socket.ConnectAsync(addresses, ctx.DnsEndPoint.Port, ct);   // the checked addresses
            return new NetworkStream(socket, ownsSocket: true);
        }
        catch
        {
            socket.Dispose();
            throw;
        }
    }
}
```

**CWE:** CWE-918

### Input validation

Validate at the boundary with DataAnnotations and model validation — never trust raw request bodies or unchecked values. Controllers with `[ApiController]` reject an invalid model with a 400 before the action runs. Minimal APIs validate DataAnnotations on parameters once `builder.Services.AddValidation()` is called (.NET 10); the source generator only covers types in the assembly that calls `AddValidation`, so a referenced library calls it too (see Microsoft Learn, "Validation in ASP.NET Core"). Projects that use FluentValidation keep it — one mechanism per project.

```csharp
// Wrong — unvalidated payload used directly
public IActionResult Create([FromBody] CreateUserDto dto)
{
    var email = dto.Email; // no format or range checks
    ...
}

// Correct — DataAnnotations validated via [ApiController] / ModelState (or AddValidation() for minimal APIs)
public class CreateUserDto
{
    [Required, EmailAddress, MaxLength(254)] public string Email { get; init; } = "";
    [Range(0, 130)] public int Age { get; init; }
}
```

**CWE:** CWE-20

### Output encoding / XSS

Rely on Razor's automatic HTML encoding of `@`-rendered values. Never pass untrusted data to `Html.Raw`, which bypasses encoding. Outside Razor, encode for the output context with `HtmlEncoder` / `JavaScriptEncoder` / `UrlEncoder`.

```csharp
// Wrong — untrusted data rendered without encoding
@Html.Raw(Model.Comment)

// Correct — Razor auto-encodes the variable for the output context
<div>@Model.Comment</div>
```

**CWE:** CWE-79

### Authentication & token validation

The API is an OAuth2/OIDC resource server: the IdP issues tokens, the API validates them. Set `Authority` (the API downloads the issuer and signing keys from the IdP's discovery document) and `Audience`; with those, `JwtBearer` validates issuer, audience, lifetime and signature by default (`ValidateIssuer`, `ValidateAudience`, `ValidateLifetime` and `RequireSignedTokens` all default to `true`). Never turn one off, never validate user tokens with a shared symmetric key (anyone who holds it can mint tokens for any user), restrict `ValidAlgorithms` to what the IdP signs with, and leave `RequireHttpsMetadata` on. Then authorize: a fallback policy makes every endpoint require an authenticated caller unless it says otherwise, and named policies carry the scopes/roles the spec requires.

```csharp
// Wrong — self-issued tokens checked with a shared secret; issuer, audience and expiry ignored
builder.Services.AddAuthentication().AddJwtBearer(o =>
    o.TokenValidationParameters = new TokenValidationParameters
    {
        ValidateIssuer = false,
        ValidateAudience = false,
        ValidateLifetime = false,
        IssuerSigningKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(config["Jwt:Secret"]!)),
    });

// Correct — validate the IdP's tokens; deny by default; policies per operation
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(o =>
    {
        o.Authority = builder.Configuration["Auth:Authority"];
        o.Audience = builder.Configuration["Auth:Audience"];
        o.TokenValidationParameters.ValidAlgorithms = [SecurityAlgorithms.RsaSha256];
        o.TokenValidationParameters.ValidateIssuerSigningKey = true;
    });

builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build())
    .AddPolicy("orders:write", p => p.RequireRole("Orders.Writer"));   // app role assigned in the IdP

group.MapPost("", CreateOrder).RequireAuthorization("orders:write");
app.MapGet("/healthz", () => Results.Ok()).AllowAnonymous();          // the only deliberate exceptions
```

**CWE:** CWE-287, CWE-347, CWE-862

### Password storage

Prefer not to store passwords: let the IdP authenticate users. If the service must, use ASP.NET Core Identity's `PasswordHasher<TUser>` — PBKDF2 with HMAC-SHA512, a random 128-bit salt and 100,000 iterations by default. That default is below OWASP's current PBKDF2-HMAC-SHA512 minimum (220,000), so raise `PasswordHasherOptions.IterationCount`. Alternatively use Argon2id through a vetted library (a new dependency → ADR) at no less than OWASP's minimum: m = 19 MiB, t = 2, p = 1. When verification returns `PasswordVerificationResult.SuccessRehashNeeded` (older iteration count or PRF), rehash and save. Password rules follow NIST SP 800-63B-4: at least 15 characters when the password is the only factor (8 when it is part of MFA), accept at least 64 characters (any Unicode, spaces included), no composition rules, no forced periodic rotation (change only on evidence of compromise), and reject passwords found in a breached/common-password list (a custom `IPasswordValidator<TUser>`). Identity's default `PasswordOptions` (6 characters plus composition rules) contradict this — override them.

```csharp
// Wrong — fast, unsalted hash: GPU-crackable, identical passwords give identical hashes
user.PasswordHash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(password)));

// Correct — Identity's hasher with a raised work factor, NIST length rules, rehash on login
builder.Services.Configure<PasswordHasherOptions>(o => o.IterationCount = 220_000);
builder.Services.Configure<IdentityOptions>(o =>
{
    o.Password.RequiredLength = 15;
    o.Password.RequireDigit = false;
    o.Password.RequireLowercase = false;
    o.Password.RequireUppercase = false;
    o.Password.RequireNonAlphanumeric = false;
});

var result = hasher.VerifyHashedPassword(user, user.PasswordHash, password);
if (result == PasswordVerificationResult.Failed)
{
    return Results.Unauthorized();
}
if (result == PasswordVerificationResult.SuccessRehashNeeded)
{
    user.PasswordHash = hasher.HashPassword(user, password);   // upgrades iteration count / PRF
    await db.SaveChangesAsync(ct);
}
```

**CWE:** CWE-916, CWE-759

### Cryptography & secure randomness

Don't design crypto; use the vetted primitives. Encrypt data with `AesGcm`: a fresh random 12-byte nonce for every message (never reuse a nonce with the same key), a 16-byte tag, and the constructor that takes the tag size (the key-only constructors are obsolete, SYSLIB0053). Keep the key in Key Vault / KMS — envelope encryption: a data key wrapped by a key-encryption key that never leaves the vault. For app-level protection of cookies, state and short-lived tokens use ASP.NET Core Data Protection (`IDataProtectionProvider.CreateProtector("purpose")`), with the key ring persisted to shared storage and encrypted at rest when there is more than one instance. Never MD5 or SHA-1 for anything security-related, never ECB or the legacy `RijndaelManaged`/`DES`/`TripleDES` classes, never `System.Random` for secrets, ids or codes (`RandomNumberGenerator.GetBytes` / `GetInt32`), compare MACs and tokens with `CryptographicOperations.FixedTimeEquals`, and never disable TLS certificate validation (`ServerCertificateCustomValidationCallback = (...) => true`) — for a private CA, trust that CA explicitly instead.

```csharp
// Wrong
var hash = MD5.HashData(data);                                               // broken (CA5351)
using var aes = Aes.Create(); aes.Mode = CipherMode.ECB;                     // leaks patterns (CA5358)
var resetCode = new Random().Next(100000, 999999);                           // predictable (CA5394)
if (providedMac == expectedMac) { /* ... */ }                                // timing side channel
handler.ServerCertificateCustomValidationCallback = (_, _, _, _) => true;    // MITM (CA5359)

// Correct
public static byte[] Encrypt(byte[] key, ReadOnlySpan<byte> plaintext, ReadOnlySpan<byte> associatedData)
{
    var nonce = RandomNumberGenerator.GetBytes(AesGcm.NonceByteSizes.MaxSize);   // 12 bytes, new every call
    var tag = new byte[AesGcm.TagByteSizes.MaxSize];                             // 16 bytes
    var ciphertext = new byte[plaintext.Length];
    using var aes = new AesGcm(key, tag.Length);
    aes.Encrypt(nonce, plaintext, ciphertext, tag, associatedData);
    return [.. nonce, .. ciphertext, .. tag];                                    // store all three together
}

var resetCode = RandomNumberGenerator.GetInt32(100000, 1000000);
var apiToken = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));
var macOk = CryptographicOperations.FixedTimeEquals(expectedMac, providedMac);
var protectedState = dataProtectionProvider.CreateProtector("Orders.ExportLink.v1").Protect(state);
```

**CWE:** CWE-327, CWE-330, CWE-208, CWE-295

### Path traversal & file upload

Never build a filesystem path from user input without proving the result stays inside the intended directory: resolve with `Path.GetFullPath(Path.Combine(root, name))` and check it starts with the root plus a directory separator (`Path.Combine` also discards the root if the input is absolute). Never use `IFormFile.FileName` as the stored name — generate one (`Path.GetRandomFileName()`) and keep the original only as escaped metadata. Cap sizes (`[RequestSizeLimit]` on the action, `FormOptions.MultipartBodyLengthLimit` for multipart bodies, Kestrel `MaxRequestBodySize` globally), check the content's signature (magic bytes) against an allowlist rather than trusting the extension or `Content-Type`, and store uploads outside the web root.

```csharp
// Wrong — "../../appsettings.json" or "C:\secrets.txt" escapes the folder; client picks the stored name
var path = Path.Combine(_uploadRoot, name);
return Results.File(File.OpenRead(path));
await using var target = File.Create(Path.Combine(_uploadRoot, file.FileName));

// Correct — reading: resolve, then prove containment
var root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(_uploadRoot)) + Path.DirectorySeparatorChar;
var full = Path.GetFullPath(Path.Combine(root, name));
if (!full.StartsWith(root, StringComparison.Ordinal))
{
    return Results.NotFound();
}

// Correct — writing an upload: size cap, content check, server-chosen name
builder.Services.Configure<FormOptions>(o => o.MultipartBodyLengthLimit = 10 * 1024 * 1024);

[HttpPost("attachments")]
[RequestSizeLimit(10 * 1024 * 1024)]
public async Task<IActionResult> Upload(IFormFile file, CancellationToken ct)
{
    var header = new byte[8];
    if (file.Length < header.Length) return BadRequest();
    await using var source = file.OpenReadStream();
    await source.ReadExactlyAsync(header, ct);
    if (!AllowedSignatures.Matches(header)) return BadRequest("Unsupported file type");  // your allowlist, e.g. %PDF

    var storedName = Path.GetRandomFileName();
    await using var target = File.Create(Path.Combine(_uploadRoot, storedName));
    await target.WriteAsync(header, ct);
    await source.CopyToAsync(target, ct);
    return Created($"/api/v1/attachments/{storedName}", null);
}
```

**CWE:** CWE-22, CWE-434

### Mass assignment & excessive data exposure

Bind requests to request DTOs that contain only what the caller may set, and return response DTOs that contain only what the caller may see. Never bind a request body into an EF Core entity (`[FromBody] Order entity`): the client can then set `OwnerId`, `Status` or `Total` (overposting), and returning the entity leaks every column and navigation (OWASP API3:2023 — Broken Object Property Level Authorization).

```csharp
// Wrong — the client controls every property, and gets every column back
[HttpPut("{orderId:guid}")]
public async Task<IActionResult> Update(Guid orderId, [FromBody] Order order)
{
    db.Orders.Update(order);
    await db.SaveChangesAsync();
    return Ok(order);
}

// Correct — request DTO in, domain method applies only permitted changes, response DTO out
public record UpdateOrderRequest([Required, MaxLength(200)] string ShippingAddress);

[HttpPut("{orderId:guid}")]
public async Task<IActionResult> Update(Guid orderId, UpdateOrderRequest request, CancellationToken ct)
{
    var ownerId = User.FindFirstValue(ClaimTypes.NameIdentifier);
    var order = await db.Orders.FirstOrDefaultAsync(o => o.Id == orderId && o.OwnerId == ownerId, ct);
    if (order is null) return NotFound();

    order.ChangeShippingAddress(request.ShippingAddress);
    await db.SaveChangesAsync(ct);
    return Ok(order.ToResponse());               // explicit mapping to OrderResponse
}
```

**CWE:** CWE-915, CWE-213

### Rate limiting & resource consumption

Bound what one caller can consume (OWASP API4:2023 — Unrestricted Resource Consumption). Use the built-in rate limiter (`AddRateLimiter`, `UseRateLimiter`, `RequireRateLimiting`), partitioned by the authenticated identity (partitioning on raw client input lets an attacker create unlimited buckets); cap request bodies (Kestrel `Limits.MaxRequestBodySize`, `[RequestSizeLimit]`); clamp page sizes; give every outbound `HttpClient` a timeout (or the resilience handler, `Microsoft.Extensions.Http.Resilience` — a new dependency, so an ADR); and give regexes over untrusted input a timeout ("Regular-expression DoS").

```csharp
// Wrong — caller picks the page size; no rate limit; default 100-second HttpClient timeout
app.MapGet("/api/v1/orders", (int pageSize, AppDbContext db) =>
    db.Orders.Take(pageSize).ToListAsync());

// Correct
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    options.AddPolicy("per-user", httpContext =>
        RateLimitPartition.GetFixedWindowLimiter(
            partitionKey: httpContext.User.FindFirstValue(ClaimTypes.NameIdentifier) ?? "anonymous",
            factory: _ => new FixedWindowRateLimiterOptions
            {
                PermitLimit = 100,
                Window = TimeSpan.FromMinutes(1),
                QueueLimit = 0
            }));
});
builder.WebHost.ConfigureKestrel(k => k.Limits.MaxRequestBodySize = 1 * 1024 * 1024);
builder.Services.AddHttpClient("payments", c => c.Timeout = TimeSpan.FromSeconds(10));

app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();                              // after authentication, so the partition sees the user

app.MapGet("/api/v1/orders", (int? pageSize, AppDbContext db, CancellationToken ct) =>
        db.Orders.AsNoTracking().OrderBy(o => o.CreatedAt)
            .Take(Math.Clamp(pageSize ?? 50, 1, 100))
            .Select(o => new OrderSummary(o.Id, o.Status.ToString(), o.CreatedAt))   // a DTO, not the entity
            .ToListAsync(ct))
    .RequireRateLimiting("per-user");
```

**CWE:** CWE-770, CWE-400

### CORS, CSRF & security headers

CORS relaxes the browser's same-origin policy; it is not access control. Use a named policy with explicit origins, methods and headers from configuration — never `AllowAnyOrigin()` with credentials (the framework rejects that combination, so the real-world mistake is `SetIsOriginAllowed(_ => true)`, which reflects any origin). CSRF matters when the browser sends credentials automatically — cookie authentication: register antiforgery (`AddAntiforgery()` + `UseAntiforgery()` after authentication/authorization) and don't call `DisableAntiforgery()` on cookie-authenticated, browser-reachable endpoints; bearer-token APIs aren't exposed to CSRF. Send HSTS (`UseHsts`, outside Development) and redirect to HTTPS, and set `X-Content-Type-Options: nosniff` and a CSP with `frame-ancestors` (for a JSON API, `default-src 'none'; frame-ancestors 'none'`).

```csharp
// Wrong — any site can make credentialed calls and read the responses
builder.Services.AddCors(o => o.AddDefaultPolicy(p =>
    p.SetIsOriginAllowed(_ => true).AllowCredentials().AllowAnyHeader().AllowAnyMethod()));

// Correct
builder.Services.AddCors(o => o.AddPolicy("spa", p => p
    .WithOrigins(builder.Configuration.GetSection("Cors:Origins").Get<string[]>() ?? [])
    .WithMethods("GET", "POST", "PUT", "DELETE")
    .WithHeaders("Authorization", "Content-Type", "X-Correlation-ID")));
builder.Services.AddAntiforgery();                     // needed only where cookies authenticate
builder.Services.AddHsts(o => { o.MaxAge = TimeSpan.FromDays(365); o.IncludeSubDomains = true; });

var app = builder.Build();
if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}
app.UseHttpsRedirection();
app.Use(async (context, next) =>
{
    var headers = context.Response.Headers;
    headers["X-Content-Type-Options"] = "nosniff";
    headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'";
    headers["Referrer-Policy"] = "no-referrer";
    await next(context);
});
app.UseCors();
app.UseAuthentication();
app.UseAuthorization();
app.UseAntiforgery();
app.MapOrderEndpoints().RequireCors("spa");
```

**CWE:** CWE-942, CWE-352, CWE-693

### XML external entities (XXE)

`XmlReaderSettings.DtdProcessing` defaults to `Prohibit` in modern .NET, so a plain `XmlReader.Create(stream)` refuses DTDs (and with them external entities and entity-expansion bombs). Keep it that way on untrusted input: don't set `DtdProcessing.Parse`, don't attach an `XmlUrlResolver`, load `XmlDocument` / `XDocument` / `DataSet` through such a reader, and cap the document size.

```csharp
// Wrong — DTDs parsed and external entities resolved: file disclosure, SSRF, "billion laughs"
var settings = new XmlReaderSettings { DtdProcessing = DtdProcessing.Parse, XmlResolver = new XmlUrlResolver() };
using var reader = XmlReader.Create(upload, settings);

// Correct — the safe defaults, stated so nobody "fixes" them, plus a size cap
var settings = new XmlReaderSettings
{
    DtdProcessing = DtdProcessing.Prohibit,
    XmlResolver = null,
    MaxCharactersInDocument = 10_000_000,
};
using var reader = XmlReader.Create(upload, settings);
var document = XDocument.Load(reader);
```

**CWE:** CWE-611, CWE-776

### Security logging & error handling

Record security events (A09:2025 — Security Logging and Alerting Failures) and handle failure without leaking or failing open (A10:2025 — Mishandling of Exceptional Conditions). Log through `ILogger` with message templates: values passed as parameters become structured properties, while a concatenated string lets a CR/LF in user input forge entries. Never log tokens, passwords, connection strings, or PII. On an error, fail closed — deny, don't continue with a half-checked request. Return errors through `AddProblemDetails` + an `IExceptionHandler` + `UseExceptionHandler()` so the client gets the shared envelope with a generic message (Recipe: Error Handling); log the exception in the handler, since in .NET 10 the middleware no longer logs exceptions a handler handled. The developer exception page exists only in Development (the `WebApplication` default) — never enable it anywhere else.

```csharp
// Wrong — concatenation (log forging), a secret in the log, stack trace to the client
_logger.LogInformation("Login for " + email + " with token " + token);
catch (Exception ex) { return Results.Problem(ex.ToString()); }
app.UseDeveloperExceptionPage();                              // unconditional, so also in production

// Correct — template + parameters, no secrets; shared envelope; generic 500
_logger.LogWarning("Authorization denied for {UserId} on order {OrderId}", userId, orderId);

builder.Services.AddProblemDetails(/* shared envelope — see Program.cs */);
builder.Services.AddExceptionHandler<AppExceptionHandler>();  // logs, then writes the problem body
app.UseExceptionHandler();
```

**CWE:** CWE-532, CWE-117, CWE-209, CWE-636

### Regular-expression DoS (ReDoS)

A backtracking regex with nested quantifiers can take exponential time on a crafted input. For any regex applied to untrusted input, pass a `matchTimeout` — or use `RegexOptions.NonBacktracking`, which runs in linear time (it rejects backreferences and lookarounds at construction). Prefer source-generated regexes (`[GeneratedRegex]`, with `matchTimeoutMilliseconds`); handle `RegexMatchTimeoutException` as a 400; and `Regex.Escape` any user text placed inside a pattern.

```csharp
// Wrong — nested quantifier, no timeout: one request pins a CPU
var ok = Regex.IsMatch(input, @"^(\w+\s?)*$");

// Correct — source-generated with a timeout; NonBacktracking for patterns you don't control
[GeneratedRegex(@"^[\w\s]{1,200}$", RegexOptions.None, matchTimeoutMilliseconds: 100)]
private static partial Regex DisplayName();

var ok = DisplayName().IsMatch(input);
var userPattern = new Regex(configuredPattern, RegexOptions.NonBacktracking, TimeSpan.FromMilliseconds(100));
```

**CWE:** CWE-1333

### Supply chain & dependencies

Make every restore reproducible and every package's origin explicit (A03:2025 — Software Supply Chain Failures). Commit a `packages.lock.json` per app project (`RestorePackagesWithLockFile`) and restore with `dotnet restore --locked-mode` in CI, so a changed graph fails instead of drifting; osv-scanner in G3-Static reads those lock files. Declare versions once in `Directory.Packages.props` (Central Package Management). Map each package to its source in `nuget.config` (package source mapping) so a public package can't stand in for an internal one, and require signed packages from trusted signers (`signatureValidationMode` = `require` with `trustedSigners`). NuGet Audit runs on every restore — for `net10.0` projects it audits transitive packages too (`NuGetAuditMode` defaults to `all`); make high and critical findings errors. No new top-level dependency without an ADR (`docs/adr/`).

```xml
<!-- Wrong — floating version, no lock file, restored from whichever feed answers first -->
<PackageReference Include="Contoso.Http.Helpers" Version="*" />

<!-- Correct — Directory.Packages.props: one pinned version per package -->
<Project>
  <PropertyGroup>
    <ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>
  </PropertyGroup>
  <ItemGroup>
    <PackageVersion Include="Contoso.Http.Helpers" Version="2.4.1" />
  </ItemGroup>
</Project>

<!-- Directory.Build.props: lock files + audit findings that fail the build -->
<PropertyGroup>
  <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  <WarningsAsErrors>$(WarningsAsErrors);NU1903;NU1904</WarningsAsErrors>
</PropertyGroup>

<!-- nuget.config: every package from one known source -->
<configuration>
  <packageSources>
    <clear />
    <add key="internal" value="https://pkgs.dev.azure.com/contoso/_packaging/feed/nuget/v3/index.json" />
  </packageSources>
  <packageSourceMapping>
    <packageSource key="internal">
      <package pattern="*" />
    </packageSource>
  </packageSourceMapping>
</configuration>
```

```bash
dotnet restore --locked-mode
```

**CWE:** CWE-1104, CWE-1357

---

## 3. Common Pitfalls

| Pitfall | Why It Hurts | Do This Instead |
|---------|-------------|-----------------|
| Injecting `DbContext` as singleton | Concurrency bugs, stale data | Use scoped lifetime (default) |
| Not using `CancellationToken` | Requests keep running after client disconnects | Pass `ct` through entire call chain |
| Exposing domain entities from API | Tight coupling, serialization issues, overposting | Use record DTOs |
| Using `async void` | Unobserved exceptions crash the process | Always `async Task` |
| No `.AsNoTracking()` on read queries | Wasted memory on change tracker | Use for all read-only queries |
| Catching `DbUpdateException` generically | Hides constraint violation details | Check `InnerException` for specifics |
| Missing `ValidateOnStart` for options | Bad config only discovered at runtime | Always validate at startup |
| No authorization fallback policy | New endpoints accidentally public | `AddAuthorizationBuilder().SetFallbackPolicy(...RequireAuthenticatedUser())`; `AllowAnonymous()` for the deliberate exceptions |
| Relying on the exception middleware to log | In .NET 10 exceptions an `IExceptionHandler` handled are no longer logged by the middleware | Log inside the handler (Recipe: Error Handling) |
| Still targeting `net8.0` | .NET 8 support ends 2026-11-10 — no security patches after that | `net10.0` in `Directory.Build.props`, .NET 10 SDK in `global.json` |

---

## 4. Integration with the SDLC Framework

### Specs → Code
- Spec endpoint table → Minimal API `.MapPost`/`.MapGet` or `[HttpPost]`/`[HttpGet]`
- Spec field constraints → FluentValidation rules in validators
- Spec error responses → `ProblemDetails` with matching status codes and `error_code` values
- Spec `security` block → authorization policies, data-classification handling, the ASVS level

### OpenAPI Alignment
- The contract is `docs/api/openapi.yaml` (design-first; `AGENTS.md` — every public API change updates
  it in the same PR).
- Generate the document the code serves at build time: `Microsoft.AspNetCore.OpenApi` (`AddOpenApi()`)
  plus `Microsoft.Extensions.ApiDescription.Server`, which writes `{ProjectName}.json` on every build.
  Set `OpenApiDocumentsDirectory` so the path is fixed (otherwise it lands in the build output):

  ```xml
  <!-- src/Orders.Api/Orders.Api.csproj -->
  <PropertyGroup>
    <OpenApiDocumentsDirectory>openapi</OpenApiDocumentsDirectory>   <!-- → src/Orders.Api/openapi/Orders.Api.json -->
  </PropertyGroup>
  ```

  .NET 10 emits OpenAPI 3.1 by default. Build-time output is JSON (YAML is served only at run time,
  via `MapOpenApi("/openapi/{documentName}.yaml")`); `oasdiff` compares a JSON document with the YAML
  contract without trouble. Build-time generation runs `Program.cs` — guard Key Vault or database
  registration that can't run in CI with the `GetDocument.Insider` entry-assembly check (Microsoft
  Learn, "Generate OpenAPI documents"). Projects already on Swashbuckle or NSwag can keep their CLI.
- CI compares what the code serves with the contract: `oasdiff breaking` **fails** on anything that
  breaks it (a removed endpoint or field, a changed type, a new required parameter);
  `oasdiff changelog` lists every other difference for the reviewer. A plain text `diff` is not a
  check — key order and JSON-vs-YAML make it differ on identical contracts.
- `[ProducesResponseType]` attributes provide spec traceability

### Test ↔ test_preview Mapping
- Each spec scenario → `[Theory]` with `[InlineData]` or `[MemberData]`
- WebApplicationFactory integration tests mirror spec acceptance criteria
- Test names encode the spec scenario ID for traceability

### ADR Compliance
- EF Core migrations include ADR reference in migration name
- ArchUnit-equivalent (`NetArchTest`) validates layer dependencies

### CI Integration
The shared gates do this already — the project adds nothing for it:
- **G1** (`unit_tests_dotnet`) finds the solution or test projects, runs `dotnet test` with coverlet,
  and gates coverage on changed lines (the `sdlc-write-tests` skill). Test projects need `coverlet.collector`.
- **G2** (`lint_dotnet`) runs `dotnet format --verify-no-changes` on changed files, at the
  `.editorconfig` severities.
- **G3-Static** runs Opengrep (SAST) and osv-scanner (dependencies, licences).

Both G1 and G2 install the SDK named by their `dotnetVersion` pipeline parameter — set it to `10.x`
for a `net10.0` project.

Project-side, keep the OpenAPI drift check in the build:

```yaml
# Relevant project build steps
- run: dotnet build src/Orders.Api -c Release     # writes src/Orders.Api/openapi/Orders.Api.json
- run: oasdiff breaking docs/api/openapi.yaml src/Orders.Api/openapi/Orders.Api.json --fail-on ERR
```
