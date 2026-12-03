# Java Dev Guidelines (Spring Boot)

> **When does Cody load this?** Whenever an approved spec targets a Java/Spring Boot backend. Assumes
> **Spring Boot 4.x** (4.1 current; 3.x left open-source support on 2026-06-30), Spring Framework 7,
> Spring Security 7, Jakarta EE 11, Jackson 3, Hibernate 7, and Maven or Gradle as build tool.
> **Java 21 or 25** (an LTS; Boot 4's floor is 17). On an existing Boot 3 codebase, follow the
> project's version (`agent.md §12.2`) and plan the upgrade with the Spring Boot 4.0 Migration Guide —
> do not mix the two APIs in one module.

---

## 1. Canonical Folder Structure

```
src/
├── main/
│   ├── java/com/company/orders/
│   │   ├── OrdersApplication.java         # @SpringBootApplication + @ConfigurationPropertiesScan
│   │   ├── config/
│   │   │   ├── SecurityConfig.java
│   │   │   ├── AppProperties.java
│   │   │   └── OpenApiConfig.java
│   │   ├── domain/
│   │   │   ├── order/
│   │   │   │   ├── OrderController.java
│   │   │   │   ├── OrderService.java
│   │   │   │   ├── OrderRepository.java
│   │   │   │   ├── Order.java              # JPA entity
│   │   │   │   ├── OrderLine.java          # JPA entity
│   │   │   │   ├── dto/
│   │   │   │   │   ├── CreateOrderRequest.java
│   │   │   │   │   └── OrderResponse.java
│   │   │   │   └── exception/
│   │   │   │       └── InsufficientStockException.java
│   │   │   └── user/
│   │   │       └── ...
│   │   └── shared/
│   │       ├── exception/
│   │       │   ├── GlobalExceptionHandler.java
│   │       │   ├── AppException.java
│   │       │   └── ResourceNotFoundException.java
│   │       ├── logging/
│   │       │   └── CorrelationFilter.java
│   │       └── persistence/
│   │           └── AuditableEntity.java
│   └── resources/
│       ├── application.yml
│       ├── application-dev.yml
│       ├── application-prod.yml
│       └── db/migration/
│           └── V1__create_orders.sql
└── test/
    ├── java/com/company/orders/
    │   ├── domain/order/
    │   │   ├── OrderControllerTest.java     # @WebMvcTest
    │   │   ├── OrderServiceTest.java        # Unit test
    │   │   └── OrderRepositoryTest.java     # @DataJpaTest
    │   └── integration/
    │       └── OrderIntegrationTest.java    # Full stack + Testcontainers
    └── resources/
        └── application-test.yml
```

No `logback-spring.xml`: Spring Boot's built-in structured logging covers the JSON output (see
Logging). Add one only for appenders Boot cannot configure.

---

## 2. Recipes

### Recipe: Dependencies (Spring Boot 4 starters)

Spring Boot 4 split auto-configuration into modules with **one starter per technology, and one test
starter per technology**. The Boot 3 names below are gone or deprecated — use the new ones.

```xml
<!-- pom.xml (excerpt) -->
<parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>4.1.1</version>
</parent>

<properties>
    <java.version>21</java.version>
</properties>

<dependencies>
    <!-- was spring-boot-starter-web (deprecated in Boot 4) -->
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webmvc</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-validation</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
    <!-- Boot 4: Flyway needs its starter, not only the Flyway jar -->
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-flyway</artifactId></dependency>
    <dependency><groupId>org.flywaydb</groupId><artifactId>flyway-database-postgresql</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-oauth2-resource-server</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId></dependency>
    <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId><scope>runtime</scope></dependency>
    <!-- springdoc 3.x is the line for Spring Boot 4 (2.x is Boot 3) -->
    <dependency><groupId>org.springdoc</groupId><artifactId>springdoc-openapi-starter-webmvc-ui</artifactId><version>3.1.1</version></dependency>

    <!-- Test starters: one per technology; each brings spring-boot-starter-test transitively -->
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webmvc-test</artifactId><scope>test</scope></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa-test</artifactId><scope>test</scope></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-security-test</artifactId><scope>test</scope></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-testcontainers</artifactId><scope>test</scope></dependency>
    <!-- Testcontainers 2.x artifact names -->
    <dependency><groupId>org.testcontainers</groupId><artifactId>testcontainers-postgresql</artifactId><scope>test</scope></dependency>
    <dependency><groupId>org.testcontainers</groupId><artifactId>testcontainers-junit-jupiter</artifactId><scope>test</scope></dependency>
</dependencies>
```

Pin the springdoc version in one place (a `<properties>` entry or the Gradle version catalog), and
add a new top-level dependency only with an ADR (`agent.md §3`).

---

### Recipe: New Endpoint

**Step 1 — Define DTOs as records**

```java
// domain/order/dto/CreateOrderRequest.java
package com.company.orders.domain.order.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.PositiveOrZero;
import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

public record CreateOrderRequest(
    @NotNull UUID customerId,
    @NotEmpty @Valid List<OrderLineRequest> lines
) {
    public record OrderLineRequest(
        @NotNull UUID productId,
        @Positive int quantity,
        @NotNull @PositiveOrZero BigDecimal unitPrice
    ) {}
}
```

```java
// domain/order/dto/OrderResponse.java
package com.company.orders.domain.order.dto;

import com.company.orders.domain.order.Order;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record OrderResponse(
    UUID id,
    UUID customerId,
    BigDecimal total,
    String status,
    Instant createdAt
) {
    public static OrderResponse from(Order entity) {
        return new OrderResponse(
            entity.getId(),
            entity.getCustomerId(),
            entity.getTotal(),
            entity.getStatus().name(),
            entity.getCreatedAt()
        );
    }
}
```

**Step 2 — Create the controller**

The caller's identity comes from the validated token (`Jwt`), never from the request body or a path
parameter — see "Broken access control / IDOR".

```java
// domain/order/OrderController.java
package com.company.orders.domain.order;

import com.company.orders.domain.order.dto.CreateOrderRequest;
import com.company.orders.domain.order.dto.OrderResponse;
import jakarta.validation.Valid;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/orders")
public class OrderController {

    private final OrderService orderService;

    public OrderController(OrderService orderService) {
        this.orderService = orderService;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public OrderResponse create(@Valid @RequestBody CreateOrderRequest request,
                                @AuthenticationPrincipal Jwt caller) {
        return orderService.create(request, caller.getSubject());
    }

    @GetMapping("/{orderId}")
    public OrderResponse getById(@PathVariable UUID orderId, @AuthenticationPrincipal Jwt caller) {
        return orderService.getById(orderId, caller.getSubject());
    }
}
```

---

### Recipe: New Service / Domain Logic

```java
// domain/order/OrderService.java
package com.company.orders.domain.order;

import com.company.orders.domain.order.dto.CreateOrderRequest;
import com.company.orders.domain.order.dto.OrderResponse;
import com.company.orders.domain.order.exception.InsufficientStockException;
import com.company.orders.shared.exception.ResourceNotFoundException;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderService {

    private static final Logger log = LoggerFactory.getLogger(OrderService.class);
    private final OrderRepository orderRepository;

    public OrderService(OrderRepository orderRepository) {
        this.orderRepository = orderRepository;
    }

    @Transactional
    public OrderResponse create(CreateOrderRequest request, String ownerId) {
        log.info("Creating order for customer={}", request.customerId());

        var order = new Order();
        order.setOwnerId(ownerId);
        order.setCustomerId(request.customerId());
        order.setStatus(OrderStatus.PENDING);

        request.lines().forEach(line -> {
            var orderLine = new OrderLine();
            orderLine.setProductId(line.productId());
            orderLine.setQuantity(line.quantity());
            orderLine.setUnitPrice(line.unitPrice());
            order.addLine(orderLine);
        });

        if (!orderRepository.hasStock(order.getLines())) {
            throw new InsufficientStockException(request.customerId());
        }

        var saved = orderRepository.save(order);
        log.info("Order created id={}", saved.getId());
        return OrderResponse.from(saved);
    }

    @Transactional(readOnly = true)
    public OrderResponse getById(UUID orderId, String ownerId) {
        // Scoped to the caller: someone else's order is "not found", never "forbidden".
        return orderRepository.findByIdAndOwnerId(orderId, ownerId)
            .map(OrderResponse::from)
            .orElseThrow(() -> new ResourceNotFoundException("Order", orderId));
    }
}
```

---

### Recipe: New Data Model / Entity

```java
// domain/order/Order.java
package com.company.orders.domain.order;

import com.company.orders.shared.persistence.AuditableEntity;
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "orders")
public class Order extends AuditableEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false, updatable = false)
    private String ownerId;                     // the token subject that created it

    @Column(nullable = false)
    private UUID customerId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 32)
    private OrderStatus status;

    @OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<OrderLine> lines = new ArrayList<>();

    public void addLine(OrderLine line) {
        lines.add(line);
        line.setOrder(this);
    }

    public BigDecimal getTotal() {
        return lines.stream()
            .map(l -> l.getUnitPrice().multiply(BigDecimal.valueOf(l.getQuantity())))
            .reduce(BigDecimal.ZERO, BigDecimal::add);
    }

    // Getters and setters omitted for brevity
}
```

```java
// domain/order/OrderRepository.java
package com.company.orders.domain.order;

import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

// hasStock(...) lives in a custom repository fragment (OrderStockQueries), omitted here.
public interface OrderRepository extends JpaRepository<Order, UUID>, OrderStockQueries {
    Optional<Order> findByIdAndOwnerId(UUID id, String ownerId);
}
```

```java
// shared/persistence/AuditableEntity.java
package com.company.orders.shared.persistence;

import jakarta.persistence.*;
import java.time.Instant;
import org.springframework.data.annotation.CreatedDate;
import org.springframework.data.annotation.LastModifiedDate;
import org.springframework.data.jpa.domain.support.AuditingEntityListener;

@MappedSuperclass
@EntityListeners(AuditingEntityListener.class)   // needs @EnableJpaAuditing on a @Configuration
public abstract class AuditableEntity {

    @CreatedDate
    @Column(updatable = false)
    private Instant createdAt;

    @LastModifiedDate
    private Instant updatedAt;

    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
```

**Flyway migration:**

```sql
-- resources/db/migration/V1__create_orders.sql
CREATE TABLE orders (
    id          UUID PRIMARY KEY,
    owner_id    VARCHAR(255) NOT NULL,
    customer_id UUID         NOT NULL,
    status      VARCHAR(32)  NOT NULL DEFAULT 'PENDING',
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ
);

CREATE INDEX idx_orders_owner ON orders(owner_id);
CREATE INDEX idx_orders_customer ON orders(customer_id);

CREATE TABLE order_lines (
    id         UUID PRIMARY KEY,
    order_id   UUID           NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id UUID           NOT NULL,
    quantity   INT            NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10,2)  NOT NULL CHECK (unit_price >= 0)
);
```

---

### Recipe: Error Handling

Every 4xx/5xx is an RFC 9457 `ProblemDetail` carrying the pack's shared error envelope
(`patterns/operational-excellence.md` → "Shared Error Model"): a stable `error_code`, the
`correlation_id`, and `errors[]` for validation failures. Unexpected exceptions become a generic 500 —
logged with the stack trace, never echoed to the client.

```java
// shared/exception/AppException.java
package com.company.orders.shared.exception;

import org.springframework.http.HttpStatus;

public abstract class AppException extends RuntimeException {

    private final HttpStatus status;
    private final String errorCode;

    protected AppException(String message, HttpStatus status, String errorCode) {
        super(message);
        this.status = status;
        this.errorCode = errorCode;
    }

    public HttpStatus getStatus() { return status; }
    public String getErrorCode() { return errorCode; }
}
```

```java
// shared/exception/ResourceNotFoundException.java
package com.company.orders.shared.exception;

import java.util.UUID;
import org.springframework.http.HttpStatus;

public class ResourceNotFoundException extends AppException {
    public ResourceNotFoundException(String resource, UUID id) {
        super("%s with id %s not found".formatted(resource, id), HttpStatus.NOT_FOUND, "NOT_FOUND");
    }
}
```

```java
// shared/exception/GlobalExceptionHandler.java
package com.company.orders.shared.exception;

import com.company.orders.shared.logging.CorrelationFilter;
import java.net.URI;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(AppException.class)
    public ProblemDetail handleAppException(AppException ex) {
        log.warn("Application error code={}: {}", ex.getErrorCode(), ex.getMessage());
        return problem(ex.getStatus(), ex.getErrorCode(), ex.getMessage());
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ProblemDetail handleValidation(MethodArgumentNotValidException ex) {
        var problem = problem(HttpStatus.UNPROCESSABLE_CONTENT, "VALIDATION_ERROR", "Request validation failed");
        problem.setProperty("errors", ex.getFieldErrors().stream()
            .map(e -> new ErrorDetail(e.getField(), e.getDefaultMessage(), e.getCode()))
            .toList());
        return problem;
    }

    // Last resort: anything unexpected is a 500 with no internals in the body (A10 — fail closed).
    @ExceptionHandler(Exception.class)
    public ProblemDetail handleUnexpected(Exception ex) {
        log.error("Unhandled exception", ex);
        return problem(HttpStatus.INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "An unexpected error occurred");
    }

    private static ProblemDetail problem(HttpStatus status, String errorCode, String detail) {
        var problem = ProblemDetail.forStatusAndDetail(status, detail);
        problem.setType(URI.create("urn:problem-type:" + errorCode.toLowerCase().replace('_', '-')));
        problem.setTitle(status.getReasonPhrase());
        problem.setProperty("error_code", errorCode);
        problem.setProperty("correlation_id", MDC.get(CorrelationFilter.MDC_KEY));
        return problem;
    }

    record ErrorDetail(String field, String message, String code) {}
}
```

`HttpStatus.UNPROCESSABLE_CONTENT` is 422 (RFC 9110's name; Spring Framework 7 deprecated the old
`UNPROCESSABLE_ENTITY`). Keep 422 or 400 consistent across the API, as the OpenAPI contract says.

---

### Recipe: Logging

Spring Boot writes **structured JSON logs** itself (since 3.4) — no logstash encoder, no
`logback-spring.xml`. MDC entries (`correlation_id`, and the trace/span ids Micrometer Tracing adds)
are included in every line.

```yaml
# resources/application-prod.yml
logging:
  structured:
    format:
      console: ecs        # or logstash / gelf — pick the format your log platform ingests
```

Locally, leave the default human-readable console pattern (`application-dev.yml` sets nothing).

```java
// shared/logging/CorrelationFilter.java
package com.company.orders.shared.logging;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.UUID;
import java.util.regex.Pattern;
import org.slf4j.MDC;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class CorrelationFilter extends OncePerRequestFilter {

    public static final String HEADER = "X-Correlation-ID";
    public static final String MDC_KEY = "correlation_id";
    // An inbound id is attacker-controlled: accept only a short, plain token (no log injection).
    private static final Pattern SAFE_ID = Pattern.compile("[A-Za-z0-9._-]{1,64}");

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain chain) throws ServletException, IOException {
        String correlationId = request.getHeader(HEADER);
        if (correlationId == null || !SAFE_ID.matcher(correlationId).matches()) {
            correlationId = UUID.randomUUID().toString();
        }
        MDC.put(MDC_KEY, correlationId);
        response.setHeader(HEADER, correlationId);
        try {
            chain.doFilter(request, response);
        } finally {
            MDC.remove(MDC_KEY);
        }
    }
}
```

Never log tokens, passwords, or PII (the `sdlc-review-security` skill, A09) — log ids, not payloads.

---

### Recipe: Configuration

```yaml
# resources/application.yml
spring:
  application:
    name: order-service
  datasource:
    url: jdbc:postgresql://${DB_HOST:localhost}:${DB_PORT:5432}/${DB_NAME:orders}
    username: ${DB_USER:orders}
    password: ${DB_PASSWORD:}          # injected at runtime from the secret store; never committed
  jpa:
    open-in-view: false
    hibernate:
      ddl-auto: validate
  flyway:
    enabled: true
  threads:
    virtual:
      enabled: true                    # Java 21+: request handling on virtual threads
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: ${OIDC_ISSUER_URI}   # the IdP (Entra ID, Cognito, Keycloak…) — no shared secret
          audiences: ${OIDC_AUDIENCE}

server:
  port: ${SERVER_PORT:8080}

app:
  cors:
    allowed-origins: ${CORS_ALLOWED_ORIGINS:http://localhost:4200}
```

```java
// config/AppProperties.java
package com.company.orders.config;

import java.util.List;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app")
public record AppProperties(Cors cors) {
    public record Cors(List<String> allowedOrigins) {}
}
```

```java
// OrdersApplication.java
package com.company.orders;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.data.jpa.repository.config.EnableJpaAuditing;

@SpringBootApplication
@ConfigurationPropertiesScan          // registers AppProperties — without it the record never binds
@EnableJpaAuditing                    // fills @CreatedDate / @LastModifiedDate
public class OrdersApplication {
    public static void main(String[] args) {
        SpringApplication.run(OrdersApplication.class, args);
    }
}
```

Do not mint or verify your own JWTs with a shared secret in a product service. The service is an
**OAuth2 resource server**: it validates tokens the organisation's identity provider issued, by the
issuer's published keys.

---

### Recipe: Security (resource server, CORS, CSRF)

```java
// config/SecurityConfig.java
package com.company.orders.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

@Configuration
@EnableMethodSecurity                  // enables @PreAuthorize on services / controllers
public class SecurityConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http) throws Exception {
        http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/actuator/health/**").permitAll()
                .requestMatchers("/api/**").authenticated()
                .anyRequest().denyAll())                          // deny by default
            .oauth2ResourceServer(oauth2 -> oauth2.jwt(Customizer.withDefaults()))
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            // Bearer tokens in the Authorization header are not sent automatically by the browser,
            // so CSRF does not apply to this stateless API. Cookie-based sessions are different —
            // see the note below.
            .csrf(csrf -> csrf.disable())
            .cors(Customizer.withDefaults());
        return http.build();
    }

    @Bean
    CorsConfigurationSource corsConfigurationSource(AppProperties props) {
        var cors = new CorsConfiguration();
        cors.setAllowedOrigins(props.cors().allowedOrigins());   // explicit list — never "*"
        cors.setAllowedMethods(java.util.List.of("GET", "POST", "PUT", "PATCH", "DELETE"));
        cors.setAllowedHeaders(java.util.List.of("Authorization", "Content-Type", "X-Correlation-ID"));
        cors.setExposedHeaders(java.util.List.of("X-Correlation-ID"));
        var source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/api/**", cors);
        return source;
    }
}
```

**When the browser holds a session cookie** (a backend-for-frontend that keeps tokens server-side, the
pattern `typescript-frontend.md` recommends for token storage), CSRF **must stay on**. Use
`.csrf(csrf -> csrf.spa())`: it issues the `XSRF-TOKEN` cookie that Angular's
`HttpClient` reads and returns as the `X-XSRF-TOKEN` header. Never disable CSRF on a cookie-session API.

Authorities come from the token's `scope`/`scp` claim (`SCOPE_orders.read`). Map an IdP's role claim
with `spring.security.oauth2.resourceserver.jwt.authorities-claim-name` (or, in Boot 4.1,
`…jwt.authorities-claim-expressions`), then guard with `@PreAuthorize("hasAuthority('SCOPE_orders.write')")`.

---

### Recipe: Testing

**Unit test with Mockito:**

```java
// test/.../domain/order/OrderServiceTest.java
package com.company.orders.domain.order;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

import com.company.orders.domain.order.dto.CreateOrderRequest;
import com.company.orders.domain.order.exception.InsufficientStockException;
import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class OrderServiceTest {

    @Mock OrderRepository orderRepository;
    @InjectMocks OrderService orderService;

    @Test
    @DisplayName("US-1234.EC-1 insufficient stock rejects the order")
    void create_withInsufficientStock_throwsConflict() {
        when(orderRepository.hasStock(any())).thenReturn(false);

        var request = new CreateOrderRequest(
            UUID.randomUUID(),
            List.of(new CreateOrderRequest.OrderLineRequest(UUID.randomUUID(), 5, BigDecimal.valueOf(9.99)))
        );

        assertThatThrownBy(() -> orderService.create(request, "user-1"))
            .isInstanceOf(InsufficientStockException.class);
    }
}
```

**Controller slice test** — Boot 4: `@WebMvcTest` moved to `org.springframework.boot.webmvc.test.autoconfigure`
(starter `spring-boot-starter-webmvc-test`), and `@MockBean` was **removed** — use Spring Framework's
`@MockitoBean`. With Spring Security on the classpath the slice applies the filter chain, so requests
need a test token (`jwt()` from `spring-security-test`).

```java
// test/.../domain/order/OrderControllerTest.java
package com.company.orders.domain.order;

import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import com.company.orders.config.AppProperties;
import com.company.orders.config.SecurityConfig;
import com.company.orders.domain.order.dto.OrderResponse;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(OrderController.class)
@Import(SecurityConfig.class)                          // the slice does not scan @Configuration classes
@EnableConfigurationProperties(AppProperties.class)    // SecurityConfig's CORS bean reads it
@ActiveProfiles("test")
class OrderControllerTest {

    @Autowired MockMvc mockMvc;
    @MockitoBean OrderService orderService;
    @MockitoBean JwtDecoder jwtDecoder;          // the slice has no issuer to fetch keys from

    @Test
    void getOrder_returnsOk() throws Exception {
        var id = UUID.randomUUID();
        when(orderService.getById(eq(id), eq("user-1"))).thenReturn(
            new OrderResponse(id, UUID.randomUUID(), BigDecimal.TEN, "PENDING", Instant.now()));

        mockMvc.perform(get("/api/v1/orders/{id}", id).with(jwt().jwt(j -> j.subject("user-1"))))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.status").value("PENDING"));
    }

    @Test
    void getOrder_withoutToken_isUnauthorized() throws Exception {
        mockMvc.perform(get("/api/v1/orders/{id}", UUID.randomUUID()))
            .andExpect(status().isUnauthorized());
    }
}
```

**Integration test with Testcontainers** — Boot 4: `@SpringBootTest` no longer provides `MockMvc` (or
`TestRestTemplate`) on its own; declare `@AutoConfigureMockMvc`. Testcontainers 2 moved the Postgres
container to `org.testcontainers.postgresql` (artifact `testcontainers-postgresql`, no generic type).

```java
// test/.../integration/OrderIntegrationTest.java
package com.company.orders.integration;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Testcontainers
class OrderIntegrationTest {

    @Container
    @ServiceConnection                     // wires spring.datasource.* to the container
    static PostgreSQLContainer postgres = new PostgreSQLContainer("postgres:17-alpine");

    @Autowired MockMvc mockMvc;
    @MockitoBean JwtDecoder jwtDecoder;     // no real IdP in CI; tokens come from jwt() in each test

    @Test
    void migrationsApplyAndAppIsHealthy() throws Exception {
        mockMvc.perform(get("/actuator/health")).andExpect(status().isOk());
    }
}
```

Both tests read `application-test.yml`, which gives the placeholders that production fills from the
environment a harmless value (no test ever contacts the IdP — `JwtDecoder` is mocked):

```yaml
# test/resources/application-test.yml
spring:
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: https://issuer.test.invalid
          audiences: orders-api
```

G1 runs these through the build's `test` phase with JaCoCo attached (the `sdlc-write-tests` skill → JUnit);
Testcontainers needs Docker, which Microsoft-hosted Ubuntu agents provide.

---

## Security-sensitive patterns

Write these correctly the first time. These are the *write-it-right-the-first-time* counterpart to the review-time checks in the `sdlc-review-security` skill (OWASP/CWE) — same CWE vocabulary, no duplication: this section says how to write it, that skill says how to find it when it wasn't. Each pattern below maps to an OWASP Top 10 (2025) / OWASP API Security category and its underlying CWE.

### Secure coding approach

**Baseline.** Code is written to **OWASP ASVS 5.0, Level 2** by default — Level 3 when the project
records `asvs_level: L3` in `agent.md §12.5` — plus whatever the spec's `security` block adds. The
risk vocabulary is the **OWASP Top 10 2025** and the **OWASP API Security Top 10 2023**.

- **Validate at the boundary, deny by default.** Every request body is a validated record; every
  route is closed unless a rule opens it (`anyRequest().denyAll()` in the Security recipe).
- **Use Spring Security and the JDK, not hand-rolled controls.** Filters, matchers, encoders and
  validators already exist; a home-made auth check or escaping routine is a finding.
- **Never own crypto or token handling.** No custom ciphers, no self-minted JWTs, no hand-parsed
  tokens — the IdP issues, the resource server validates.
- **Least privilege.** Narrow scopes on endpoints, a database user with only the grants the service
  needs, a workload identity with only the cloud permissions it uses.
- **Fail closed.** An exception, a timeout or a missing claim ends in "denied", never "allowed".
- **Secrets only from the secret store, at runtime.** Never in code, `application*.yml` defaults,
  test fixtures or logs.
- **Log security events, not secrets.** Authentication and authorization failures are logged with
  the correlation id; tokens, passwords and PII never are.

| Concern | Use this (Spring / JDK built-in) |
|---|---|
| Authentication (API) | `oauth2ResourceServer(o -> o.jwt(...))` + `issuer-uri` / `audiences` (Security recipe) |
| Authorization | `authorizeHttpRequests` deny-by-default + `@PreAuthorize` (`@EnableMethodSecurity`), queries scoped to the caller |
| Input validation | Jakarta Bean Validation (`@Valid` on request records) |
| SQL | Spring Data / JPA bound parameters, `JdbcClient` `.param(...)` |
| Password hashing | `PasswordEncoderFactories.createDelegatingPasswordEncoder()` (or delegate login to the IdP) |
| Encryption | JCA `Cipher` with `AES/GCM/NoPadding` (or Google Tink); keys in cloud KMS |
| Random tokens / IVs | `java.security.SecureRandom` |
| Constant-time compare | `java.security.MessageDigest.isEqual` |
| Secrets | `@ConfigurationProperties` bound from env vars / secret-store integration |
| Outbound HTTP | `RestClient` with `HttpClientSettings` (timeouts, redirects, Boot 4.1 `InetAddressFilter`) |
| TLS to private CAs | Spring Boot SSL bundles (`spring.ssl.bundle.*`) — never a trust-all `TrustManager` |
| CSRF / CORS / headers | Spring Security `csrf()`, `cors()`, default `headers()` |
| Error responses | `ProblemDetail` via `@RestControllerAdvice` (Error Handling recipe) |
| Logging | SLF4J + Boot structured logging; Spring Security authentication / authorization events |
| XML / JSON parsing | JAXP factories with DTDs off; Boot's `JsonMapper`, no default typing |

**What the gates catch for Java — and what only review catches:**

| Gate | Tool | Catches |
|---|---|---|
| G1 | gitleaks | Committed secrets (keys, tokens, connection strings) |
| G2 | Checkstyle FP rules (`framework/pipelines/checkstyle-fp.xml`) | FP-01 empty catch / catch `Throwable`, FP-02 `System.out` / `printStackTrace()`, FP-09 `@SuppressWarnings` without `// reason:` |
| G2 | Spotless (when the build declares it) | Formatting drift |
| G3-Static | Opengrep (SAST) | FP-05 hard-coded URLs / ports / secrets, FP-10 SQL string concatenation — the shipped ruleset is **only these two rules** |
| G3-Static | osv-scanner | Known CVEs in dependencies, licences |
| G3-Static (optional) | OWASP Dependency-Check | Dependency CVEs, when the project wires it |
| G3-Deploy | OWASP ZAP | Passive baseline by default (headers, cookies, info leaks); active XSS / SQLi probing **only** with `zapScanMode: full` |
| Review only | the `sdlc-review-security` skill | Access control and IDOR, business-logic abuse, SSRF intent, crypto and algorithm choices, mass assignment, token validation, everything else in this section |

No gate proves the code is secure — most of this section is enforced by writing it right and by review.

**References:** [OWASP ASVS 5.0](https://owasp.org/www-project-application-security-verification-standard/) ·
[OWASP Top 10 2025](https://owasp.org/Top10/2025/) ·
[OWASP API Security Top 10 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) ·
[OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/) (Password Storage, Cryptographic Storage,
SSRF Prevention, XXE Prevention, Deserialization, File Upload, Mass Assignment, Logging, REST Security) ·
[Oracle Secure Coding Guidelines for Java SE](https://www.oracle.com/java/technologies/javase/seccodeguide.html) ·
[Spring Security reference](https://docs.spring.io/spring-security/reference/).

### SQL injection

Never build queries by concatenating user input. Use JPA/Spring Data parameter binding or `PreparedStatement` so input is always treated as data, never SQL.

```java
// Wrong — user input concatenated into the query string
String jpql = "SELECT u FROM User u WHERE u.email = '" + email + "'";
em.createQuery(jpql, User.class).getResultList();

// Correct — bound parameter (Spring Data derived query is equivalent)
em.createQuery("SELECT u FROM User u WHERE u.email = :email", User.class)
  .setParameter("email", email)
  .getResultList();
```

**CWE:** CWE-89

### OS command injection

Do not pass concatenated strings to `Runtime.exec`. Use `ProcessBuilder` with an explicit argument list so the shell never re-parses attacker-controlled tokens.

```java
// Wrong — shell parses concatenated user input
Runtime.getRuntime().exec("ping " + host);

// Correct — argument vector, no shell interpretation
new ProcessBuilder("ping", "-c", "1", host).start();
```

**CWE:** CWE-78

### Broken access control / IDOR

Guard every endpoint, and scope every lookup to the authenticated caller — never trust an id from the
request to belong to them. Another user's resource is **404**, not 403: a 403 confirms it exists.

```java
// Wrong — any authenticated user can read any order by guessing the id
@GetMapping("/orders/{id}")
OrderResponse get(@PathVariable UUID id) {
    return OrderResponse.from(orderRepository.findById(id).orElseThrow());
}

// Correct — authority check + query scoped to the token's subject; foreign ids are "not found"
@PreAuthorize("hasAuthority('SCOPE_orders.read')")
@GetMapping("/orders/{id}")
OrderResponse get(@PathVariable UUID id, @AuthenticationPrincipal Jwt caller) {
    return orderRepository.findByIdAndOwnerId(id, caller.getSubject())
        .map(OrderResponse::from)
        .orElseThrow(() -> new ResourceNotFoundException("Order", id));
}
```

**CWE:** CWE-639, CWE-862

### Secrets handling

Never hard-code credentials, tokens, or keys. Read them from externalized configuration or a secret store injected at runtime.

```java
// Wrong — secret compiled into the artifact
private static final String API_KEY = "sk_live_9f2b...";

// Correct — bound from configuration that the platform fills from its secret store
@ConfigurationProperties(prefix = "payment")
public record PaymentProperties(String apiKey) {}   // payment.api-key ← env var / secret store
```

**CWE:** CWE-798

### Insecure deserialization

Never deserialize untrusted bytes with `ObjectInputStream`. With JSON, never enable default typing and
never use class names as type ids — declare the allowed subtypes explicitly. (Jackson 3 lives in
`tools.jackson.*`; only the annotations keep `com.fasterxml.jackson.annotation`.)

```java
// Wrong — native deserialization of untrusted input executes arbitrary gadget chains
Object o = new ObjectInputStream(request.getInputStream()).readObject();

// Wrong — the payload chooses the Java class to instantiate
@JsonTypeInfo(use = JsonTypeInfo.Id.CLASS)
public interface OrderEvent {}

// Correct — logical type names, closed list of subtypes
@JsonTypeInfo(use = JsonTypeInfo.Id.NAME, property = "type")
@JsonSubTypes({
    @JsonSubTypes.Type(value = OrderPlaced.class, name = "order-placed"),
    @JsonSubTypes.Type(value = OrderCancelled.class, name = "order-cancelled")
})
public sealed interface OrderEvent permits OrderPlaced, OrderCancelled {}
```

Use the auto-configured `JsonMapper`. In Boot 4, defining your own `ObjectMapper` bean no longer
replaces it — customise through `JsonMapperBuilderCustomizer` instead.

**CWE:** CWE-502

### XML external entities (XXE)

Disable DTDs and external entity resolution on every XML parser before parsing untrusted documents.

```java
// Wrong — default parser resolves external entities (file disclosure / SSRF)
DocumentBuilderFactory dbf = DocumentBuilderFactory.newInstance();
Document doc = dbf.newDocumentBuilder().parse(input);

// Correct — DTDs and external entities disabled
DocumentBuilderFactory dbf = DocumentBuilderFactory.newInstance();
dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
dbf.setFeature("http://xml.org/sax/features/external-general-entities", false);
dbf.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
dbf.setXIncludeAware(false);
Document doc = dbf.newDocumentBuilder().parse(input);
```

The same applies to the other JAXP factories: `XMLInputFactory` (StAX) —
`setProperty(XMLInputFactory.SUPPORT_DTD, false)` and
`setProperty(XMLInputFactory.IS_SUPPORTING_EXTERNAL_ENTITIES, false)`; `SAXParserFactory` — the same
`disallow-doctype-decl` feature as above; `TransformerFactory` / `SchemaFactory` —
`setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "")` and `ACCESS_EXTERNAL_STYLESHEET` /
`ACCESS_EXTERNAL_SCHEMA` set to `""`.

**CWE:** CWE-611

### SSRF

Any URL the caller influences is fetched through a **dedicated client for untrusted URLs**:
allowlist scheme and host, **do not follow redirects**, reject internal addresses, and time out. An
allowlist checked once before the fetch is not enough — a `302` to `http://169.254.169.254/`, or a
DNS answer for an allowed name that points at `10.0.0.5`, walks straight past it. Use `RestClient`
(the synchronous client to use with Spring Framework 7; `RestTemplate` is in maintenance).

```java
// Wrong — allowlist checked, then a client that follows redirects and connects to any address
URI uri = URI.create(userSuppliedUrl);
if (!"https".equals(uri.getScheme()) || !ALLOWED_HOSTS.contains(uri.getHost())) {
    throw new IllegalArgumentException("host not allowed");
}
String body = restClient.get().uri(uri).retrieve().body(String.class);

// Correct (Boot 4.1) — no redirects, timeouts, and only external addresses may be connected to
HttpClientSettings settings = HttpClientSettings.defaults()
    .withRedirects(HttpRedirects.DONT_FOLLOW)
    .withTimeouts(Duration.ofSeconds(2), Duration.ofSeconds(5))          // connect, read
    .withInetAddressFilter(InetAddressFilter.externalAddresses());
RestClient untrustedFetcher = RestClient.builder()
    .requestFactory(ClientHttpRequestFactoryBuilder.jdk().build(settings))
    .build();

URI uri = URI.create(userSuppliedUrl);
if (!"https".equals(uri.getScheme()) || !ALLOWED_HOSTS.contains(uri.getHost())) {
    throw new IllegalArgumentException("host not allowed");
}
String body = untrustedFetcher.get().uri(uri).retrieve().body(String.class);
```

`InetAddressFilter` (`org.springframework.boot.http.client`, new in 4.1) is an *allow* filter: only
addresses it matches may be called. `externalAddresses()` matches routable addresses that are not
loopback, private (`10/8`, `172.16/12`, `192.168/16`, `fc00::/7`), multicast or RFC 6890
special-purpose (which includes link-local `169.254.0.0/16`, the cloud metadata range). Pass it
per client as above, or declare an `InetAddressFilter` `@Bean` to apply it to every auto-configured
client builder — but a global bean also restricts calls to your own internal services, so the
dedicated client is usually the right shape.

**Without Boot 4.1**, build the same thing from the JDK: `HttpClient.newBuilder()
.followRedirects(HttpClient.Redirect.NEVER).connectTimeout(...)` wrapped in
`new JdkClientHttpRequestFactory(httpClient)` (with `setReadTimeout(...)`), and before the call
resolve the host and reject the request if any address is internal:

```java
for (InetAddress a : InetAddress.getAllByName(uri.getHost())) {
    if (a.isLoopbackAddress() || a.isSiteLocalAddress() || a.isLinkLocalAddress()
            || a.isAnyLocalAddress() || a.isMulticastAddress()) {
        throw new IllegalArgumentException("address not allowed");
    }
}
```

That pre-check is weaker: the client resolves the name again, so **DNS rebinding** (a short-TTL
record that answers public first, internal second) can still slip through, and
`isSiteLocalAddress()` does not cover IPv6 unique-local (`fc00::/7`) or CGNAT (`100.64/10`). If you
must follow redirects, re-validate every hop yourself. Whatever the code does, the robust layer is
**network egress control** — the workload can reach only the hosts it needs (egress firewall / NSG /
security group, metadata service hardened, e.g. IMDSv2 on AWS).

**CWE:** CWE-918

### Input validation & output encoding

Validate all inbound data at the boundary with Bean Validation, and rely on contextual output encoding (e.g. Thymeleaf auto-escaping) rather than emitting raw user input into responses.

```java
// Wrong — unvalidated input, raw echo into HTML
@PostMapping("/greet")
String greet(@RequestBody String name, Model model) {
    model.addAttribute("msg", "<b>" + name + "</b>"); // XSS via th:utext / raw write
    return "greeting";
}

// Correct — validated DTO at the boundary; template auto-escapes on output
record GreetRequest(@NotBlank @Size(max = 50) String name) {}

@PostMapping("/greet")
String greet(@Valid @RequestBody GreetRequest req, Model model) {
    model.addAttribute("name", req.name()); // th:text escapes contextually
    return "greeting";
}
```

**CWE:** CWE-20, CWE-79

### Authentication & token validation

The service is an OAuth2 resource server (Security recipe, Configuration recipe). Tokens are
validated by **signature against the issuer's JWKS**, plus **issuer, audience, expiry and not-before**.
With Boot properties that is `issuer-uri` + `audiences`; `jws-algorithms` defaults to `RS256` —
widen it only to the asymmetric algorithms your IdP actually uses. Never accept user tokens signed
with a shared HS256 secret, never turn off signature checks, and never decode a JWT by hand to "just
read a claim". (A07:2025)

```java
// Wrong — a shared secret: anyone holding config can mint tokens for any user; no audience check
@Bean
JwtDecoder jwtDecoder(@Value("${app.jwt.secret}") String secret) {
    return NimbusJwtDecoder.withSecretKey(new SecretKeySpec(secret.getBytes(UTF_8), "HmacSHA256")).build();
}

// Correct — issuer's published keys, pinned algorithm, issuer + exp/nbf + audience validated
@Bean
JwtDecoder jwtDecoder(@Value("${spring.security.oauth2.resourceserver.jwt.issuer-uri}") String issuer) {
    NimbusJwtDecoder decoder = NimbusJwtDecoder.withIssuerLocation(issuer)
        .jwsAlgorithm(SignatureAlgorithm.RS256)
        .build();
    decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
        JwtValidators.createDefaultWithIssuer(issuer),
        new JwtClaimValidator<List<String>>(JwtClaimNames.AUD,
            aud -> aud != null && aud.contains("orders-api"))));
    return decoder;
}
```

Prefer the properties alone; write a `JwtDecoder` bean only when you need more. Once you declare
one, Boot's auto-configured decoder backs off — and the `audiences` property with it — so the bean
must add the audience validator itself, as above.

**CWE:** CWE-287, CWE-347

### Password storage

Prefer not to store passwords at all: delegate sign-in to the IdP. When the service must own
credentials, hash with an adaptive, salted algorithm through Spring Security's `PasswordEncoder` —
never a plain digest. `PasswordEncoderFactories.createDelegatingPasswordEncoder()` encodes with
bcrypt and stores an `{id}` prefix (`{bcrypt}…`), so the algorithm can be upgraded later without
breaking existing hashes. Design choices and the ADR template: `patterns/security.md` →
"Credential & Password Storage". (A04:2025, A07:2025)

```java
// Wrong — fast, unsalted digest: GPU-crackable in hours
String hash = HexFormat.of().formatHex(
    MessageDigest.getInstance("SHA-256").digest(password.getBytes(UTF_8)));   // MD5 is worse

// Correct — adaptive hash behind the delegating encoder
@Bean
PasswordEncoder passwordEncoder() {
    return PasswordEncoderFactories.createDelegatingPasswordEncoder();   // {bcrypt}, cost 10
}

// Correct — Argon2id at the OWASP minimum (needs org.bouncycastle:bcprov-jdk18on → ADR)
@Bean
PasswordEncoder passwordEncoder() {
    var argon2 = new Argon2PasswordEncoder(16, 32, 1, 19 * 1024, 2);   // salt, hash, p=1, m=19 MiB (in KiB), t=2
    return new DelegatingPasswordEncoder("argon2",
        Map.of("argon2", argon2, "bcrypt", new BCryptPasswordEncoder()));  // still verifies old {bcrypt} hashes
}
```

- **OWASP minimums** (Password Storage Cheat Sheet): Argon2id m=19 MiB, t=2, p=1 · scrypt N=2^17,
  r=8, p=1 · bcrypt cost ≥ 10 (only the first 72 bytes count — current Spring Security rejects longer
  input, so a long non-ASCII passphrase can hit it; Argon2id has no such limit) · PBKDF2-HMAC-SHA256
  ≥ 600,000 iterations when FIPS-140 is required. Note `Argon2PasswordEncoder.defaultsForSpringSecurity_v5_8()`
  uses 16 MiB and `Pbkdf2PasswordEncoder.defaultsForSpringSecurity_v5_8()` 310,000 iterations — both
  below these minimums, hence the explicit constructor arguments
  (`new Pbkdf2PasswordEncoder("", 16, 600_000, SecretKeyFactoryAlgorithm.PBKDF2WithHmacSHA256)` for FIPS).
- **Rehash on login**: `DelegatingPasswordEncoder.upgradeEncoding(...)` reports hashes made with an old
  id or old parameters; provide a `UserDetailsPasswordService` and `DaoAuthenticationProvider` calls
  its `updatePassword(...)` after a successful login.
- **Password rules — NIST SP 800-63B-4**: minimum 15 characters when the password is the only factor
  (8 when it is part of MFA); accept at least 64; no composition rules (no "one digit, one symbol");
  no forced periodic rotation (change on evidence of compromise); check new passwords against a
  breached-password blocklist.

**CWE:** CWE-916, CWE-759

### Cryptography & secure randomness

Use authenticated encryption — `AES/GCM/NoPadding` with a fresh random 12-byte IV per message,
never reused under the same key — or Google Tink, which gets these details right for you. Keys live
in the cloud KMS, using envelope encryption (`patterns/security.md` → "Cryptography & Key
Management"). No MD5 or SHA-1 for anything security-relevant, no ECB: `Cipher.getInstance("AES")`
with no mode **defaults to ECB** in the JDK's provider. Tokens, IVs, salts and ids come from
`SecureRandom`, never `java.util.Random` or `Math.random()`. Compare MACs and tokens with
`MessageDigest.isEqual` (constant time), not `Arrays.equals` / `String.equals`. Never install a
trust-all `TrustManager` or an always-true `HostnameVerifier`. (A04:2025)

```java
// Wrong — ECB mode, predictable IV, timing-leaky compare, TLS validation switched off
Cipher cipher = Cipher.getInstance("AES");                    // = AES/ECB/PKCS5Padding
byte[] iv = new byte[16]; new Random().nextBytes(iv);
boolean ok = Arrays.equals(expectedMac, presentedMac);
HttpsURLConnection.setDefaultHostnameVerifier((host, session) -> true);

// Correct — AES-GCM, fresh SecureRandom IV, context bound as AAD, constant-time compare
private static final SecureRandom RNG = new SecureRandom();

byte[] iv = new byte[12];
RNG.nextBytes(iv);                                              // never reuse an IV with this key
Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
cipher.init(Cipher.ENCRYPT_MODE, dataKey, new GCMParameterSpec(128, iv));
cipher.updateAAD(recordId.getBytes(UTF_8));                     // ties the ciphertext to its record
byte[] ciphertext = cipher.doFinal(plaintext);                  // store iv || ciphertext

boolean ok = MessageDigest.isEqual(expectedMac, presentedMac);
```

For a private CA, trust it explicitly with a Spring Boot SSL bundle (`spring.ssl.bundle.pem.<name>.truststore.certificate`,
applied to a client with `HttpClientSettings.ofSslBundle(...)`) — not by disabling validation.

**CWE:** CWE-327, CWE-330, CWE-208, CWE-295

### Path traversal & file upload

Never build a file path from user input by concatenation. Resolve against a fixed base,
`normalize()`, and check the result still `startsWith(base)`; for stored uploads, do not use the
client's file name at all — generate one. Cap upload size (`spring.servlet.multipart.max-file-size`,
default 1MB; `spring.servlet.multipart.max-request-size`, default 10MB). Decide the type by content
(magic bytes), not by extension or the client-sent `Content-Type`, and store uploads outside the
web root. (A01:2025)

```java
// Wrong — "../../etc/passwd" or an absolute path escapes the directory; type taken on trust
Path target = Path.of("/data/uploads/" + file.getOriginalFilename());
Files.copy(file.getInputStream(), target);

// Correct — fixed base, generated name, containment check, content-based type check
private static final Path BASE = Path.of("/data/uploads").toAbsolutePath().normalize();

Path target = BASE.resolve(UUID.randomUUID() + ".pdf").normalize();
if (!target.startsWith(BASE)) {
    throw new IllegalArgumentException("invalid path");
}
if (!startsWithPdfMagic(file.getInputStream())) {              // "%PDF-" — or Apache Tika (ADR)
    throw new IllegalArgumentException("unsupported file type");
}
Files.copy(file.getInputStream(), target);
```

When reading a file the caller names, do the same `BASE.resolve(name).normalize()` +
`startsWith(BASE)` check; use `toRealPath()` as well if the directory can contain symlinks.

**CWE:** CWE-22, CWE-434

### Mass assignment & excessive data exposure

Bind requests into **request records** that hold only the fields the caller may set, and return
**response records** that hold only the fields the caller may see — the pattern the New Endpoint
recipe already uses. Never bind a request body into a JPA entity (the caller can then set `ownerId`,
`status`, `price`…), and never return an entity (every column, and every lazy relation, leaks).
(API3:2023 Broken Object Property Level Authorization)

```java
// Wrong — the entity is both the input and the output
@PutMapping("/orders/{id}")
Order update(@PathVariable UUID id, @RequestBody Order order) {
    return orderRepository.save(order);
}

// Correct — narrow request record in, response record out, ownership enforced in the service
record UpdateDeliveryNoteRequest(@NotBlank @Size(max = 500) String deliveryNote) {}

@PutMapping("/orders/{id}/delivery-note")
OrderResponse update(@PathVariable UUID id, @Valid @RequestBody UpdateDeliveryNoteRequest req,
                     @AuthenticationPrincipal Jwt caller) {
    return OrderResponse.from(orderService.updateDeliveryNote(id, caller.getSubject(), req.deliveryNote()));
}
```

**CWE:** CWE-915, CWE-213

### Rate limiting & resource consumption

Every resource a request can consume has a limit. Rate-limit at the gateway (Azure API Management,
AWS API Gateway) — or in the app with Bucket4j (a new dependency, so an ADR). Cap request and
upload sizes, cap page sizes, put connect and read timeouts on every outbound client, and keep
pools bounded (`spring.datasource.hikari.maximum-pool-size`; virtual threads are cheap but the
database and downstream services are not). (API4:2023 Unrestricted Resource Consumption)

```java
// Wrong — unbounded result set; outbound client with no timeouts
@GetMapping("/orders")
List<OrderResponse> all() {
    return orderRepository.findAll().stream().map(OrderResponse::from).toList();
}

// Correct — paged with a capped page size; timeouts on every client
@GetMapping("/orders")
List<OrderResponse> list(@PageableDefault(size = 20) Pageable pageable, @AuthenticationPrincipal Jwt caller) {
    return orderService.listFor(caller.getSubject(), pageable).map(OrderResponse::from).getContent();
}

// Correct — in-app rate limit with Bucket4j (one bucket per client key, e.g. the token's subject)
Bucket bucket = Bucket.builder()
    .addLimit(limit -> limit.capacity(50).refillGreedy(10, Duration.ofSeconds(1)))
    .build();
if (!bucket.tryConsume(1)) {
    throw new TooManyRequestsException();                   // → 429 via the Error Handling recipe
}
```

```yaml
spring:
  data:
    web:
      pageable:
        max-page-size: 100        # default 2000
  servlet:
    multipart:
      max-file-size: 5MB
      max-request-size: 5MB
  http:
    clients:
      connect-timeout: 2s         # no default — the underlying client's own applies
      read-timeout: 5s
```

`TooManyRequestsException` is your own `AppException` subclass (status 429, `error_code`
`RATE_LIMITED`).

**CWE:** CWE-770, CWE-400

### CORS, CSRF & security headers

CORS and CSRF are configured in the Security recipe: an explicit origin list, never `*`; CSRF off only
for the stateless bearer-token API, **on** (`csrf.spa()`) whenever the browser holds a session
cookie. Spring Security writes secure headers by default — `Cache-Control`, `X-Content-Type-Options:
nosniff`, `Strict-Transport-Security` (on HTTPS requests; behind a TLS-terminating proxy set
`server.forward-headers-strategy` so the app knows), `X-Frame-Options: DENY`. Never call
`headers(h -> h.disable())`. A service that serves HTML adds a Content-Security-Policy — it is not on
by default. (A02:2025)

```java
// Wrong — default headers removed; any origin may make credentialed calls
http.headers(headers -> headers.disable());
cors.setAllowedOriginPatterns(List.of("*"));
cors.setAllowCredentials(true);

// Correct — keep the defaults, add a CSP for HTML responses; origins from configuration
http.headers(headers -> headers
    .contentSecurityPolicy(csp -> csp.policyDirectives("default-src 'self'; frame-ancestors 'none'")));
cors.setAllowedOrigins(props.cors().allowedOrigins());
```

**CWE:** CWE-942, CWE-352, CWE-693

### Security logging & error handling

The Error Handling recipe already returns a generic 500 with no internals, and the Logging recipe
validates the inbound correlation id. Keep it that way: never log tokens, passwords, session ids or
PII — log ids, not payloads. Log injection (CR/LF forging fake log lines) is handled by Boot's
structured JSON logging, which escapes values, and by never putting raw header values in the MDC.
Errors **fail closed**. Stack traces never reach clients — Boot's
`spring.web.error.include-stacktrace` (Boot 4's name for the former `server.error.*` properties)
defaults to `never`; do not change it in any profile that can reach production. Publish Spring
Security's authentication and authorization events and log failures, so brute force and probing
are visible. (A09:2025, A10:2025)

```java
// Wrong — secret in the log, raw input concatenated, and an error that grants access
log.info("Calling payments with token " + bearerToken + " for " + request.getParameter("email"));
try {
    allowed = policyClient.isAllowed(subject, orderId);
} catch (Exception e) {
    allowed = true;                                          // fail open
}

// Correct — ids only, placeholders, deny on error
log.info("Calling payments for order {}", orderId);
try {
    allowed = policyClient.isAllowed(subject, orderId);
} catch (PolicyUnavailableException e) {
    log.warn("Policy check failed for order {}; denying", orderId, e);
    allowed = false;                                         // fail closed
}

// Correct — security events published and logged (correlation_id comes from the MDC)
@Bean
AuthenticationEventPublisher authenticationEventPublisher(ApplicationEventPublisher publisher) {
    return new DefaultAuthenticationEventPublisher(publisher);
}

@Bean
AuthorizationEventPublisher authorizationEventPublisher(ApplicationEventPublisher publisher) {
    return new SpringAuthorizationEventPublisher(publisher);  // denials only; grants are not published by default
}

@Component
class SecurityEventLog {
    private static final Logger log = LoggerFactory.getLogger(SecurityEventLog.class);

    @EventListener
    void onAuthenticationFailure(AbstractAuthenticationFailureEvent event) {
        log.warn("authentication_failure reason={}", event.getException().getClass().getSimpleName());
    }

    @EventListener
    void onAuthorizationDenied(AuthorizationDeniedEvent<?> event) {
        log.warn("authorization_denied");
    }
}
```

**CWE:** CWE-532, CWE-117, CWE-209, CWE-636

### Regular-expression DoS (ReDoS)

`java.util.regex` is a backtracking engine: a pattern with nested or overlapping quantifiers can take
exponential time on a crafted input and pin a request thread. Never apply such patterns to untrusted
input; bound the input length **before** matching; precompile patterns into `static final` fields;
prefer possessive quantifiers / simple character classes. Never compile a user-supplied pattern
with `java.util.regex` — use RE2/J (`com.google.re2j.Pattern`, linear time; a new dependency → ADR).

```java
// Wrong — nested quantifier on unbounded input; pattern recompiled per call
boolean ok = Pattern.compile("^(\\w+\\s?)*$").matcher(input).matches();
Pattern userPattern = Pattern.compile(request.filter());          // attacker writes the regex

// Correct — bounded length, linear pattern, compiled once
private static final Pattern NAME = Pattern.compile("^[\\w ]{1,100}$");

boolean ok = input.length() <= 100 && NAME.matcher(input).matches();
com.google.re2j.Pattern userPattern = com.google.re2j.Pattern.compile(request.filter());
```

**CWE:** CWE-1333

### Supply chain & dependencies

Let Spring Boot's dependency management pick versions — do not override a Boot-managed version
without a reason in the PR, and never use dynamic versions (`+`, `latest.release`, open ranges).
Pin the build tool: commit the Maven or Gradle wrapper with `distributionSha256Sum` set, and check
the Gradle wrapper JAR against Gradle's published checksums (wrapper validation). Verify downloaded
artifacts: Gradle dependency verification (`gradle/verification-metadata.xml`, generated with
`./gradlew --write-verification-metadata sha256 help`), or Maven with strict checksums
(`--strict-checksums` / `<checksumPolicy>fail</checksumPolicy>`). No new top-level dependency
without an ADR (`AGENTS.md`). osv-scanner in G3-Static flags known-vulnerable versions and licences;
fix by upgrading through the BOM, not by suppressing. (A03:2025)

```groovy
// Wrong — floating versions and an overridden Boot-managed version
dependencies {
    implementation 'com.example:pdf-tools:+'
    implementation 'tools.jackson.core:jackson-databind:3.0.0'      // Boot already manages this
}

// Correct — Boot-managed versions, explicit pins only for unmanaged libraries (ADR-linked)
dependencies {
    implementation 'org.springframework.boot:spring-boot-starter-webmvc'
    implementation 'com.example:pdf-tools:4.2.1'                     // ADR-012
}
```

```properties
# gradle/wrapper/gradle-wrapper.properties  (Maven: .mvn/wrapper/maven-wrapper.properties)
distributionUrl=https\://services.gradle.org/distributions/gradle-<version>-bin.zip
distributionSha256Sum=<sha256 published for that distribution>
```

**CWE:** CWE-1104, CWE-1357

---

## 3. Common Pitfalls

| Pitfall | Why It Hurts | Do This Instead |
|---------|-------------|-----------------|
| `spring.jpa.open-in-view=true` (default) | Lazy loading in controllers causes N+1 queries, ties view to session | Set to `false`, use `@EntityGraph` or DTOs |
| Field injection (`@Autowired` on fields) | Untestable without Spring context, hides dependencies | Constructor injection (implicit with single constructor) |
| Returning JPA entities from controllers | Exposes internal schema, circular refs break Jackson | Always map to response records |
| `@Transactional` on private methods | Spring AOP proxy doesn't intercept private calls | Keep transactional methods public |
| Catching `Exception` in `@Service` | Swallows Spring-managed TX rollback signals | Let `AppException` propagate to handler |
| Missing `ddl-auto: validate` in prod | Hibernate can silently alter schema | Use Flyway/Liquibase exclusively |
| No `@Transactional(readOnly = true)` on reads | Missed Hibernate flush-mode optimization | Always annotate read-only service methods |
| Embedding business logic in controllers | Breaks testability and reuse | Controllers only validate + delegate |
| Boot 3 APIs on Boot 4 (`@MockBean`, `spring-boot-starter-web`, `com.fasterxml.jackson.databind`) | Removed or deprecated; mixed code fails to compile or silently uses the wrong module | `@MockitoBean`, `spring-boot-starter-webmvc`, `tools.jackson.*` (see Dependencies) |
| Defining an `ObjectMapper` bean to "configure Jackson" | Boot 4 keeps its own `JsonMapper`; your bean is ignored by MVC | `JsonMapperBuilderCustomizer` or `spring.jackson.*` properties |
| `Cipher.getInstance("AES")` | The JDK default transformation is AES/ECB — no IV, identical blocks leak | `AES/GCM/NoPadding` with a random 12-byte IV (Cryptography & secure randomness) |
| Spring's default `Argon2PasswordEncoder` / `Pbkdf2PasswordEncoder` parameters | Below the OWASP minimums (16 MiB; 310,000 iterations) | Explicit constructor parameters (Password storage) |
| Returning a `Page` with a client-chosen size and no cap | One request can pull the whole table (API4:2023) | `spring.data.web.pageable.max-page-size` + a sane default |
| A shared-secret JWT (`app.jwt.secret`) in a product service | Secret sprawl; every service can mint tokens | OAuth2 resource server against the IdP's `issuer-uri` |
| `@ConfigurationProperties` record with no `@ConfigurationPropertiesScan` | The bean never exists; injection fails at startup | Scan on the application class (Configuration recipe) |

---

## 4. Integration with the SDLC Framework

### Specs → Code
- Spec endpoint table → `@RequestMapping` + DTO records
- Spec field constraints → Jakarta Validation annotations on DTOs
- Spec error codes → custom `AppException` subclasses with matching `errorCode` (the `error_code` field)

### OpenAPI Alignment
- The contract is `docs/api/openapi.yaml` (design-first; `AGENTS.md` — every public API change updates
  it in the same PR). `springdoc-openapi` 3.x renders what the code actually serves at `/v3/api-docs`.
- CI compares the two: the `springdoc-openapi-maven-plugin` `generate` goal fetches the document while
  the app runs in the `integration-test` phase (`spring-boot-maven-plugin` `start`/`stop`); then
  `oasdiff breaking` **fails** on anything that breaks the contract, and `oasdiff changelog` lists every
  other difference for the reviewer. A plain text `diff` is not a check — key order and JSON-vs-YAML
  make it differ on identical contracts.
- `@Operation`, `@ApiResponse` annotations keep the generated document readable and traceable to the spec.

### Test ↔ test_preview Mapping
- Each spec scenario → a test whose `@DisplayName` starts with the `test_preview` id (`US-####.AC-n`);
  `@ParameterizedTest` with named sources for edge cases
- `@WebMvcTest` covers HTTP contract and authorization; unit tests cover logic branches
- Testcontainers integration tests validate the full stack

### ADR Compliance
- Flyway migration filenames reference ADR IDs (e.g., `V3__adr007_add_audit_columns.sql`)
- Architecture fitness functions run as `@ArchTest` (ArchUnit)

### CI Integration
The shared gates do this already — the project adds nothing for it:
- **G1** (`unit_tests_java`) detects `pom.xml` / `build.gradle(.kts)`, runs the build's `test`
  phase/task with JaCoCo attached, and gates coverage on changed lines (the `sdlc-write-tests` skill).
- **G2** (`lint_java`) runs Checkstyle's FP rules on changed files (FP-01 empty catch / catch
  `Throwable`, FP-02 `System.out`/`printStackTrace`, FP-09 `@SuppressWarnings` without
  `// reason:`), and Spotless when the build declares it.
- **G3-Static** runs Opengrep (SAST) and osv-scanner (dependencies, licences).

Project-side, keep the OpenAPI drift check in the build:

```yaml
# Relevant project build steps
- run: ./mvnw -B verify -Pci                 # includes the springdoc generate goal in integration-test
- run: oasdiff breaking docs/api/openapi.yaml target/openapi.json --fail-on ERR
```
