# Python Dev Guidelines (FastAPI / Flask)

> **When does Cody load this?** Whenever an approved spec targets a Python backend service. FastAPI is the default for new greenfield projects; Flask guidance applies when extending existing Flask codebases.
>
> **Targets (minimums, not pins):** Python ≥ 3.12 · FastAPI on a release that installs Starlette ≥ 0.48 (the RFC 9110 status names, e.g. `HTTP_422_UNPROCESSABLE_CONTENT`) · Pydantic v2 (≥ 2.0) with `pydantic-settings` · SQLAlchemy ≥ 2.0 (2.0-style `select()`, `async_sessionmaker`). Exact versions live in the project's lock file.

---

## 1. Canonical Folder Structure

```
src/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app factory
│   ├── config.py                # pydantic-settings
│   ├── dependencies.py          # Shared DI providers
│   ├── exceptions.py            # Custom exception hierarchy
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── correlation.py       # Request correlation ID
│   │   └── logging.py           # Request/response logging
│   ├── domain/
│   │   ├── __init__.py
│   │   ├── orders/
│   │   │   ├── __init__.py
│   │   │   ├── router.py        # Endpoints
│   │   │   ├── service.py       # Business logic
│   │   │   ├── models.py        # Pydantic schemas
│   │   │   ├── entities.py      # SQLAlchemy models
│   │   │   └── repository.py    # Data access
│   │   └── users/
│   │       └── ...
│   └── infrastructure/
│       ├── __init__.py
│       ├── database.py          # Async engine + session factory
│       ├── logging.py           # structlog config
│       └── events.py            # Event publishing
├── migrations/
│   ├── env.py
│   └── versions/
├── tests/
│   ├── conftest.py              # Shared fixtures
│   ├── unit/
│   │   └── domain/
│   │       └── orders/
│   │           ├── test_service.py
│   │           └── test_models.py
│   └── integration/
│       └── domain/
│           └── orders/
│               └── test_router.py
├── pyproject.toml
├── alembic.ini
└── .env.example
```

---

## 2. Recipes

### Recipe: New Endpoint

**Step 1 — Define the Pydantic request/response models**

```python
# app/domain/orders/models.py
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class OrderLineCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(gt=0, le=1000)
    unit_price: Decimal = Field(ge=0, decimal_places=2)


class OrderCreate(BaseModel):
    customer_id: UUID
    lines: list[OrderLineCreate] = Field(min_length=1)

    @field_validator("lines")
    @classmethod
    def no_duplicate_products(cls, v: list[OrderLineCreate]) -> list[OrderLineCreate]:
        product_ids = [line.product_id for line in v]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Duplicate product IDs in order lines")
        return v


class OrderResponse(BaseModel):
    id: UUID
    customer_id: UUID
    total: Decimal
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
```

**Step 2 — Create the router**

```python
# app/domain/orders/router.py
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.dependencies import CurrentUser, get_current_user
from app.domain.orders.models import OrderCreate, OrderResponse
from app.domain.orders.service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])  # every endpoint below depends on get_current_user


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new order",
    responses={409: {"description": "Insufficient stock"}},
)
async def create_order(
    body: OrderCreate,
    user: CurrentUser = Depends(get_current_user),
    service: OrderService = Depends(),
) -> OrderResponse:
    return await service.create(body, created_by=user.id)


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    responses={404: {"description": "Order not found or not owned by the caller"}},
)
async def get_order(
    order_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    service: OrderService = Depends(),
) -> OrderResponse:
    return await service.get_by_id(order_id, requester_id=user.id)
```

**Step 3 — Register the router**

```python
# app/main.py
from fastapi import FastAPI

from app.config import get_settings
from app.domain.orders.router import router as orders_router
from app.exceptions import register_exception_handlers
from app.middleware.correlation import CorrelationMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=settings.app_version)
    app.add_middleware(CorrelationMiddleware)
    register_exception_handlers(app)
    app.include_router(orders_router, prefix="/api/v1")
    return app


app = create_app()
```

---

### Recipe: New Service / Domain Logic

```python
# app/domain/orders/service.py
from uuid import UUID

import structlog
from fastapi import Depends

from app.domain.orders.entities import Order, OrderLine
from app.domain.orders.models import OrderCreate, OrderResponse
from app.domain.orders.repository import OrderRepository
from app.exceptions import ConflictError, NotFoundError

logger = structlog.get_logger()


class OrderService:
    def __init__(self, repo: OrderRepository = Depends()) -> None:
        self.repo = repo

    async def create(self, data: OrderCreate, created_by: UUID) -> OrderResponse:
        logger.info("creating_order", customer_id=str(data.customer_id))

        order = Order(
            customer_id=data.customer_id,
            created_by=created_by,
            lines=[
                OrderLine(
                    product_id=line.product_id,
                    quantity=line.quantity,
                    unit_price=line.unit_price,
                )
                for line in data.lines
            ],
        )

        if not await self.repo.check_stock(order.lines):
            raise ConflictError("Insufficient stock for one or more products")

        saved = await self.repo.save(order)
        logger.info("order_created", order_id=str(saved.id))
        return OrderResponse.model_validate(saved)

    async def get_by_id(self, order_id: UUID, requester_id: UUID) -> OrderResponse:
        # Owner-scoped lookup (IDOR): someone else's order looks exactly like a missing one — 404.
        # repo.get_for_owner runs select(Order).where(Order.id == order_id, Order.created_by == owner_id)
        order = await self.repo.get_for_owner(order_id, owner_id=requester_id)
        if order is None:
            raise NotFoundError("Order", order_id)
        return OrderResponse.model_validate(order)
```

---

### Recipe: New Data Model / Entity

```python
# app/domain/orders/entities.py
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    created_by: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    lines: Mapped[list["OrderLine"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )

    @property
    def total(self) -> Decimal:
        return sum(line.subtotal for line in self.lines)


class OrderLine(Base):
    __tablename__ = "order_lines"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True))
    quantity: Mapped[int]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    order: Mapped["Order"] = relationship(back_populates="lines")

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity
```

**Alembic migration pattern:**

```python
# migrations/versions/20240115_001_create_orders.py
"""create orders tables

Revision ID: a1b2c3d4
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "a1b2c3d4"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("customer_id", UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("created_by", UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_table(
        "order_lines",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("order_id", UUID(as_uuid=True), sa.ForeignKey("orders.id")),
        sa.Column("product_id", UUID(as_uuid=True), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("order_lines")
    op.drop_table("orders")
```

---

### Recipe: Error Handling

Every 4xx/5xx leaves the service in the pack's shared error envelope (`patterns/operational-excellence.md`): RFC 9457 problem details (`type`, `title`, `status`, `detail`, `instance`) plus a stable `error_code`, the `correlation_id`, and `errors[]` for validation failures, served as `application/problem+json`. Register handlers for the app's own errors, request validation, Starlette's `HTTPException` (covers FastAPI's, routing 404s and the 401s from `get_current_user`) and a catch-all that logs the exception and returns a generic 500 — never the exception text.

```python
# app/exceptions.py
from http import HTTPStatus
from typing import Any
from uuid import UUID

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = structlog.get_logger()


class ErrorDetail(BaseModel):
    field: str
    message: str
    code: str


class ErrorResponse(BaseModel):
    """Shared envelope — RFC 9457 + error_code + correlation_id (patterns/operational-excellence.md)."""

    type: str = "about:blank"
    title: str
    status: int
    error_code: str
    detail: str | None = None
    instance: str | None = None
    correlation_id: str
    errors: list[ErrorDetail] = Field(default_factory=list)


class AppError(Exception):
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, detail: str, context: dict[str, Any] | None = None):
        self.detail = detail
        self.context = context or {}  # logged, never sent to the client
        super().__init__(detail)


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "NOT_FOUND"

    def __init__(self, resource: str, resource_id: UUID | str):
        super().__init__(
            detail=f"{resource} not found",
            context={"resource": resource, "id": str(resource_id)},
        )


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    error_code = "CONFLICT"


class ValidationError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    error_code = "VALIDATION_ERROR"


def problem(
    request: Request,
    status_code: int,
    error_code: str,
    detail: str | None = None,
    errors: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    # request.state, not the structlog contextvar: the catch-all 500 handler runs outside the middleware
    correlation_id = getattr(request.state, "correlation_id", "")
    body = ErrorResponse(
        title=HTTPStatus(status_code).phrase,
        status=status_code,
        error_code=error_code,
        detail=detail,
        instance=request.url.path,
        correlation_id=correlation_id,
        errors=errors or [],
    )
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers={**(headers or {}), "X-Correlation-ID": correlation_id},
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        logger.info("app_error", error_code=exc.error_code, **exc.context)
        return problem(request, exc.status_code, exc.error_code, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            ErrorDetail(field=".".join(str(p) for p in e["loc"]), message=e["msg"], code=e["type"])
            for e in exc.errors()  # loc/msg/type only — never echo e["input"] (may hold PII)
        ]
        return problem(request, status.HTTP_422_UNPROCESSABLE_CONTENT, "VALIDATION_ERROR",
                       "Request validation failed", errors)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return problem(request, exc.status_code, f"HTTP_{exc.status_code}",
                       headers=exc.headers)  # keeps WWW-Authenticate on 401s

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_error", path=request.url.path)  # stack trace to the log only
        return problem(request, status.HTTP_500_INTERNAL_SERVER_ERROR, "INTERNAL_ERROR")
```

---

### Recipe: Logging

```python
# app/infrastructure/logging.py
import structlog


def configure_logging(json_output: bool = True) -> None:
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if json_output:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
```

```python
# app/middleware/correlation.py
import re
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

# Accept the caller's id only if it is short and harmless; anything else (CR/LF, quotes, 10 kB) is replaced
SAFE_CORRELATION_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


class CorrelationMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        inbound = request.headers.get("X-Correlation-ID", "")
        correlation_id = (
            inbound if SAFE_CORRELATION_ID.fullmatch(inbound) else str(uuid.uuid4())
        )
        request.state.correlation_id = correlation_id  # read by the error handlers
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(correlation_id=correlation_id)

        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
```

---

### Recipe: Configuration

```python
# app/config.py
from functools import lru_cache

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "OrderService"
    app_version: str = "1.0.0"
    debug: bool = False

    database_url: PostgresDsn
    database_pool_size: int = Field(default=5, ge=1, le=50)

    redis_url: str = "redis://localhost:6379/0"

    # OAuth2 / OIDC resource server — the IdP issues and signs tokens; this service only validates
    # them (Security-sensitive patterns → "Authentication & token validation"). No signing secret here.
    oidc_issuer: str                # exact `iss`, e.g. https://login.microsoftonline.com/<tenant>/v2.0
    oidc_audience: str              # this API's identifier, e.g. api://orders
    oidc_jwks_url: str              # `jwks_uri` from the issuer's /.well-known/openid-configuration
    oidc_algorithms: tuple[str, ...] = ("RS256",)   # asymmetric allowlist; never "none" or HS256
    oidc_user_id_claim: str = "sub"  # claim holding the immutable user id (Entra ID: "oid")

    cors_allowed_origins: list[str] = Field(default_factory=list)   # explicit origins; never "*"

    log_json: bool = True
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

---

### Recipe: Testing

**Fixtures (conftest.py):**

```python
# tests/conftest.py
from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.dependencies import CurrentUser, get_current_user
from app.domain.orders.entities import Base
from app.infrastructure.database import get_session
from app.main import create_app


def get_test_settings() -> Settings:
    return Settings(
        database_url="postgresql+asyncpg://test:test@localhost:5433/testdb",
        oidc_issuer="https://idp.test/",
        oidc_audience="api://orders-test",
        oidc_jwks_url="https://idp.test/.well-known/jwks.json",
    )


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    settings = get_test_settings()
    engine = create_async_engine(str(settings.database_url))
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def test_user() -> CurrentUser:
    return CurrentUser(id=uuid4(), scopes=frozenset({"orders.read", "orders.write"}))


@pytest.fixture
async def client(
    db_session: AsyncSession, test_user: CurrentUser
) -> AsyncGenerator[AsyncClient, None]:
    app = create_app()
    app.dependency_overrides[get_settings] = get_test_settings
    app.dependency_overrides[get_session] = lambda: db_session
    # Authenticated as test_user without an IdP; token validation itself has its own unit tests
    app.dependency_overrides[get_current_user] = lambda: test_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

**Unit test:**

```python
# tests/unit/domain/orders/test_service.py
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.domain.orders.models import OrderCreate, OrderLineCreate
from app.domain.orders.service import OrderService
from app.exceptions import ConflictError


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    repo.check_stock.return_value = True
    return repo


@pytest.fixture
def service(mock_repo):
    svc = OrderService.__new__(OrderService)
    svc.repo = mock_repo
    return svc


@pytest.mark.asyncio
async def test_create_order_insufficient_stock(service, mock_repo):
    mock_repo.check_stock.return_value = False
    data = OrderCreate(
        customer_id=uuid4(),
        lines=[OrderLineCreate(product_id=uuid4(), quantity=5, unit_price="9.99")],
    )
    with pytest.raises(ConflictError, match="Insufficient stock"):
        await service.create(data, created_by=uuid4())
```

**Integration test:**

```python
# tests/integration/domain/orders/test_router.py
from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_order_returns_201(client: AsyncClient):
    payload = {
        "customer_id": str(uuid4()),
        "lines": [
            {"product_id": str(uuid4()), "quantity": 2, "unit_price": "19.99"}
        ],
    }
    response = await client.post("/api/v1/orders", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "pending"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_nonexistent_order_returns_404(client: AsyncClient):
    response = await client.get(f"/api/v1/orders/{uuid4()}")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["status"] == 404
    assert body["error_code"] == "NOT_FOUND"
    assert body["correlation_id"] == response.headers["X-Correlation-ID"]


@pytest.mark.asyncio
async def test_invalid_order_returns_422_with_field_errors(client: AsyncClient):
    payload = {"customer_id": str(uuid4()), "lines": []}  # min_length=1
    response = await client.post("/api/v1/orders", json=payload)
    assert response.status_code == 422
    body = response.json()
    assert body["error_code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["field"] == "body.lines"
```

---

## Security-sensitive patterns

Write these idioms correctly the first time — insecure versions of them are among the most common (and most damaging) defects in FastAPI/Flask services. These are the *write-it-right-the-first-time* counterpart to the review-time checks in the `sdlc-review-security` skill (OWASP/CWE) — same CWE vocabulary, no duplication: this section says how to write it, that skill says how to find it when it wasn't.

### Secure coding approach

**Baseline.** Build to **OWASP ASVS 5.0 Level 2** by default — **Level 3** when the project records
`asvs_level: L3` in `agent.md §12.5` — plus whatever the Story spec's `security` block adds (auth,
data_classification, pii). Name risks with **OWASP Top 10 2025** and the **OWASP API Security Top 10
2023**, the same categories the `sdlc-review-security` skill walks.

**Principles**

1. **Validate at the boundary; deny by default.** Every request body, query and path parameter goes
   through a Pydantic model or a typed parameter with bounds; use allowlists (hosts, file types, sort
   fields) rather than denylists; every router carries an auth dependency, so a new endpoint is never
   public by accident.
2. **Use the framework's security features; don't hand-roll them.** `fastapi.security`, dependencies
   for authorization, `CORSMiddleware`, Pydantic validation, exception handlers, Jinja2 autoescaping —
   each replaces code that is easy to get subtly wrong.
3. **Never write your own crypto or token handling.** The IdP issues and signs tokens; the service only
   validates them. No home-made token formats, no custom ciphers, no password table when the IdP can
   authenticate users.
4. **Least privilege.** A database user that can't run DDL in production; a managed identity / cloud
   role scoped to the exact Key Vault, bucket or queue; tokens requested with the narrowest scopes; a
   scope or role check per sensitive operation.
5. **Fail closed.** A failed validation, token check, authorization check or dependency call denies the
   request. No `except Exception: pass`, no "allow if the policy service is down".
6. **Secrets come from the secret store at runtime** — never from source, `.env` files committed to the
   repo, container images or pipeline YAML (gitleaks blocks them at G1). Hold them in `SecretStr`.
7. **Log security events, never secrets or PII.** Authentication failures, authorization denials,
   validation and rate-limit rejections, with the `correlation_id` — never tokens, passwords,
   connection strings or personal data.

**Concern → use this (Python / FastAPI built-in or standard library)**

| Concern | Use this |
|---|---|
| API authentication | OAuth2/OIDC resource server: `fastapi.security.HTTPBearer` + PyJWT `jwt.decode(...)` with keys from `PyJWKClient` (the issuer's JWKS) |
| Authorization | A `Depends()` per scope/role, plus an owner filter in the query (`select(...).where(... owner_id == ...)`) |
| Input validation | Pydantic v2 request models — `Field` constraints, `ConfigDict(extra="forbid")`; `Annotated[int, Query(ge=1, le=100)]` for parameters |
| Data access | SQLAlchemy 2 `select()` / `text()` with bound parameters |
| Output encoding | `response_model` for JSON; Jinja2 autoescaping (`select_autoescape()`, on by default for `.html` in Flask) for HTML |
| Password hashing | The IdP; otherwise `argon2-cffi` `PasswordHasher` (Argon2id) |
| Encryption of data | `cryptography` — `AESGCM` or `Fernet` — with keys from the cloud KMS (envelope encryption) |
| Random secrets, ids, codes | `secrets.token_urlsafe` / `secrets.token_bytes` / `secrets.choice` |
| Comparing secrets / MACs | `hmac.compare_digest` |
| Secrets | `pydantic-settings` + `SecretStr`, fed from the secret store (e.g. `azure-keyvault-secrets` + `DefaultAzureCredential`, or values the platform injects) |
| CORS | `fastapi.middleware.cors.CORSMiddleware` with explicit origins |
| CSRF (cookie auth only) | `SameSite` cookies + a CSRF token + an `Origin` check; Flask: Flask-WTF `CSRFProtect` |
| Abuse / resource limits | Rate limits at the API gateway, or `slowapi` in-app; `Query(le=...)` page caps; `httpx` timeouts |
| Errors | `app.exception_handler(...)` returning the shared RFC 9457 envelope; `debug=False` in every deployed environment |
| Outbound HTTP | `httpx` (redirects off by default) with explicit timeouts; `requests` only with `allow_redirects=False` and `timeout=` |
| Serialization | `json`, Pydantic `model_validate_json`, `yaml.safe_load` — never `pickle` on untrusted data |
| XML | `defusedxml` |
| Files and paths | `pathlib.Path.resolve()` + `Path.is_relative_to()`; generated names; `tempfile.mkstemp` / `NamedTemporaryFile` (never `tempfile.mktemp`) |
| Processes | `subprocess.run([...])` with an argument list, no `shell=True` |
| Regex on untrusted input | Bounded input + patterns without nested quantifiers; `google-re2` (`import re2`) for user-supplied patterns |

**What the gates catch for Python — and what only review catches**

| Gate | Tool | What it catches for Python |
|---|---|---|
| G1 | gitleaks | Committed secrets: keys, tokens, connection strings with passwords |
| G2 | `lint_types_python` — Ruff on the FP rules + mypy | Ruff runs only `S110`/`E722` (empty / bare `except`, FP-01), `T201` (`print`, FP-02), `B006` (mutable defaults, FP-03), `ASYNC210`–`ASYNC251` (blocking I/O in async code, FP-08), `PGH004` (blanket `noqa`, FP-09); mypy type-checks changed files. This is hygiene, not a security scan |
| G3-Static | Opengrep | The shipped ruleset is two rules: FP-05 (hard-coded URLs, ports, secrets) and FP-10 (SQL built by string concatenation) |
| G3-Static | osv-scanner | Known-vulnerable PyPI packages (it reads the lock file: `requirements.txt`, `uv.lock`, `poetry.lock`, `pylock.toml`, …) and licences |
| G3-Static (optional) | Bandit (`enableBandit: true`) | Python-specific SAST at medium+ severity: `pickle`/`yaml.load`, `shell=True`, `verify=False`, weak hashes, `random` for secrets, … |
| G3-Deploy | OWASP ZAP | Passive baseline by default: missing security headers, cookie flags, CORS misconfiguration. Active checks (XSS, SQL injection) only with `zapScanMode: full`, against a disposable environment |
| Review only | the `sdlc-review-security` skill | Access control (IDOR, the right scope on the right endpoint), business logic, SSRF intent (which hosts and why), crypto and algorithm choices, token validation settings, data exposure, whether limits fit the endpoint |

Most of this section is therefore enforced by review, not by a gate: write it right here. Running
`ruff check --select S` locally (Ruff's port of the Bandit rules) catches a good part of what Bandit
would, before you push.

**References:** OWASP ASVS 5.0 · OWASP Cheat Sheet Series ("Authentication", "Password Storage",
"Cryptographic Storage", "Secrets Management", "Server Side Request Forgery Prevention", "Query
Parameterization", "OS Command Injection Defense", "Deserialization", "XML External Entity
Prevention", "File Upload", "Mass Assignment", "REST Security", "Cross-Site Request Forgery
Prevention", "HTTP Headers", "Logging", "Error Handling", "Denial of Service") · Python
documentation, "Security Considerations" (`library/security_warnings`) and "XML vulnerabilities" ·
NIST SP 800-63B-4.

### SQL / query injection

Never build SQL by string interpolation. Use parameterized queries or the ORM so user data is always bound, never concatenated. Identifiers (sort column, table) can't be bound — map them through an allowlist.

```python
# Wrong — user input concatenated into SQL
await session.execute(text(f"SELECT * FROM users WHERE email = '{email}'"))

# Correct — parameter binding (SQLAlchemy 2 Core / ORM)
await session.execute(text("SELECT * FROM users WHERE email = :email"), {"email": email})
user = await session.scalar(select(User).where(User.email == email))
```

**CWE:** CWE-89

### OS command injection

Never interpolate untrusted input into a shell string. Avoid `os.system` and `shell=True`; pass an argument list so the OS never re-parses the input. Put `--` before user-supplied file names so they can't be read as options.

```python
# Wrong — shell parses attacker-controlled input
os.system(f"convert {filename} out.png")
subprocess.run(f"convert {filename} out.png", shell=True)

# Correct — argument list, no shell
subprocess.run(["convert", "--", filename, "out.png"], check=True, timeout=30)
```

**CWE:** CWE-78

### Broken access control / IDOR

Scope every resource lookup to the authenticated caller. An id from the request is not proof of ownership — filter by owner, don't just fetch by id. Return 404 (not 403) so the response doesn't confirm the resource exists.

```python
# Wrong — any authenticated user can read any order
order = await session.get(Order, order_id)

# Correct — lookup constrained to the caller
order = await session.scalar(
    select(Order).where(Order.id == order_id, Order.owner_id == current_user.id)
)
if order is None:
    raise HTTPException(status_code=404)
```

**CWE:** CWE-639, CWE-862

### Secrets handling

Never hard-code keys, passwords, or connection strings. Read them from configuration or a secret store at runtime, and type them `SecretStr` so they don't show up in `repr()`, logs or tracebacks.

```python
# Wrong — secret baked into source
STRIPE_KEY = "sk_live_51H8x…"

# Correct — from the secret store via settings (pydantic-settings)
class Settings(BaseSettings):
    stripe_key: SecretStr  # injected from Key Vault / the secret store

settings = Settings()
stripe.api_key = settings.stripe_key.get_secret_value()  # unwrap only at the point of use
```

**CWE:** CWE-798

### Unsafe deserialization

Never deserialize untrusted input with `pickle` (or `shelve`, `marshal`, `jsonpickle`) or a full YAML loader — they can execute arbitrary code. Use JSON (ideally straight into a Pydantic model) or `yaml.safe_load`.

```python
# Wrong — arbitrary code execution on untrusted input
data = pickle.loads(request_body)
config = yaml.load(user_text, Loader=yaml.Loader)   # or yaml.unsafe_load(user_text)

# Correct — safe parsers only
config = yaml.safe_load(user_text)
data = OrderCreate.model_validate_json(request_body)
```

**CWE:** CWE-502

### SSRF

A URL supplied by the caller and fetched server-side must be checked against an allowlist of schemes and hosts — and the check must hold for the request actually sent. Two things defeat a host allowlist on its own: **redirects** (an allowed host answers `302 Location: http://169.254.169.254/…`) and **DNS** (an allowed or attacker-registered name resolves to a private address). So: no automatic redirects (or re-run the whole check on every hop), resolve the host and reject anything that isn't a public address (`ipaddress`: private, loopback, link-local, reserved, shared, IPv4-mapped), and set short timeouts. `requests` follows redirects by default (`allow_redirects=False` to stop it); `httpx` does not unless you pass `follow_redirects=True`.

Be honest about the limit: this is check-then-connect — the client resolves the name again when it connects, so a DNS-rebinding answer can still differ from the one you checked. The robust control sits outside the code: send user-directed fetches through an egress proxy with a destination allowlist, and block the metadata endpoint and private ranges with network policy. The code check is the second layer.

```python
# Wrong — host checked once, then redirects and DNS decide where the request really goes
if urlsplit(user_url).hostname in ALLOWED_HOSTS:
    resp = requests.get(user_url)          # follows redirects, no timeout

# Correct — allowlist, public addresses only, no redirects, short timeouts
import asyncio, ipaddress, socket
from urllib.parse import urlsplit

async def assert_public_destination(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS:
        raise HTTPException(status_code=400, detail="URL not permitted")
    infos = await asyncio.get_running_loop().getaddrinfo(
        parts.hostname, parts.port or 443, type=socket.SOCK_STREAM
    )
    for *_, sockaddr in infos:
        ip = ipaddress.ip_address(sockaddr[0])
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:               # private, loopback, link-local (169.254.169.254), reserved
            raise HTTPException(status_code=400, detail="URL not permitted")

await assert_public_destination(user_url)
async with httpx.AsyncClient(follow_redirects=False, timeout=httpx.Timeout(5.0, connect=2.0)) as client:
    resp = await client.get(user_url)
if resp.is_redirect:                       # don't follow — or re-check resp.headers["location"] first
    raise HTTPException(status_code=502, detail="Upstream redirect not permitted")
```

**CWE:** CWE-918

### Input validation

Validate at the boundary with an explicit pydantic model or schema — never trust raw request bodies or ad-hoc `dict` access. Bound every string and number (`max_length`, `ge`/`le`) and every list (`max_length`) — unbounded input is a resource-consumption bug as well as a validation one.

```python
# Wrong — untyped payload used directly
async def create_user(payload: dict):
    email = payload["email"]  # no type, format, or bound checks

# Correct — pydantic model validates at the boundary
class CreateUser(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=0, le=130)

async def create_user(payload: CreateUser): ...
```

**CWE:** CWE-20

### Output encoding / XSS

Keep template autoescaping on and never mark untrusted data as safe. Let the template engine encode user data for the output context. Never build a template *from* user input — that is template injection, which runs code on the server, not just XSS.

```python
# Wrong — untrusted data marked safe / user input inside the template source
return render_template_string("<div>" + comment + "</div>")
return Markup(comment)

# Correct — autoescaped template renders the variable
return render_template("comment.html", comment=comment)
# comment.html: <div>{{ comment }}</div>  {# Jinja2 autoescape on #}
# Outside Flask: Environment(loader=..., autoescape=select_autoescape())
```

**CWE:** CWE-79, CWE-1336

### Authentication & token validation

The service is an **OAuth2/OIDC resource server**: the organisation's IdP authenticates users and issues access tokens; the service validates every token and never mints user tokens itself. Validate the **signature** with the issuer's published keys (JWKS, from the OIDC discovery document's `jwks_uri`), the **issuer** (exact match), the **audience** (this API — which also rejects ID tokens and tokens meant for other APIs), and **expiry**; accept only an explicit asymmetric algorithm allowlist (`RS256`, `ES256`). Never take the algorithm from the token header, never accept `alg: none`, and never use HS256 with a shared secret for user tokens — anyone holding the secret can mint a token for any user. Any failure — including the JWKS endpoint being unreachable — is a 401. Then check the scope/role the operation needs (a 403 when it's missing).

```python
# Wrong — signature not checked / shared secret / algorithm list that includes "none"
claims = jwt.decode(token, options={"verify_signature": False})
claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256", "none"])

# Correct — app/dependencies.py
from functools import lru_cache
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.config import Settings, get_settings

bearer = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    id: UUID                     # the IdP's immutable user id (claim set by oidc_user_id_claim)
    scopes: frozenset[str] = frozenset()


@lru_cache
def get_jwks_client(jwks_url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(jwks_url, cache_keys=True, timeout=5)   # JWK set cached (default 300 s)


def get_current_user(  # sync on purpose: FastAPI runs it in the threadpool, so a JWKS fetch never blocks the loop
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise unauthorized
    try:
        signing_key = get_jwks_client(settings.oidc_jwks_url).get_signing_key_from_jwt(creds.credentials)
        claims = jwt.decode(
            creds.credentials,
            signing_key,
            algorithms=list(settings.oidc_algorithms),   # allowlist, e.g. ["RS256"]
            audience=settings.oidc_audience,
            issuer=settings.oidc_issuer,
            options={"require": ["exp", "iss", "aud", settings.oidc_user_id_claim]},
            leeway=30,                                    # seconds of clock skew
        )
        return CurrentUser(
            id=claims[settings.oidc_user_id_claim],
            scopes=frozenset(claims.get("scp", "").split()),   # claim name depends on the IdP: scp / scope / roles
        )
    except (jwt.PyJWTError, ValueError) as exc:   # bad token, JWKS fetch error, malformed id: fail closed
        raise unauthorized from exc


def require_scope(scope: str):
    def check(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if scope not in user.scopes:
            raise HTTPException(status.HTTP_403_FORBIDDEN)
        return user
    return check
```

**CWE:** CWE-287, CWE-347

### Password storage

Prefer not to store passwords at all: delegate authentication to the IdP. If the service must keep credentials (`patterns/security.md` → "Credential & Password Storage" decides when), hash them with **Argon2id** via `argon2-cffi`. Its `PasswordHasher()` defaults (the RFC 9106 low-memory profile, 64 MiB) are above the OWASP minimum; never configure below **m = 19 MiB, t = 2, p = 1** — `memory_cost` is in **KiB**, so that is `memory_cost=19_456`. Fallbacks, in order: **scrypt** N=2^17, r=8, p=1 (`hashlib.scrypt` — raise `maxmem` above 128 MiB; OpenSSL's default limit is 32 MiB); **bcrypt** cost ≥ 10 only for legacy hashes (it silently ignores input beyond 72 bytes); **PBKDF2-HMAC-SHA256** ≥ 600,000 iterations only where FIPS-140 is required. Verify, and rehash on successful login when the parameters have been raised (`check_needs_rehash`). Hashing is deliberately slow — call it through `await run_in_threadpool(...)` (`fastapi.concurrency`) from async code (FP-08).

Password policy follows **NIST SP 800-63B-4**: at least **15 characters** when the password is the only factor (8 when it is used with MFA); accept at least **64**; no composition rules (no "one digit, one symbol"); no forced periodic rotation — change only on evidence of compromise; check every new password against a blocklist of breached and common passwords.

```python
# Wrong — fast, unsalted hashes: a GPU tries billions of guesses a second
password_hash = hashlib.sha256(password.encode()).hexdigest()
password_hash = hashlib.md5(password.encode()).hexdigest()

# Correct — Argon2id with argon2-cffi
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

ph = PasswordHasher()   # floor if memory-constrained: PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1)


def hash_password(password: str) -> str:
    return ph.hash(password)   # random salt per hash, stored inside the encoded hash


def verify_password(stored_hash: str, password: str) -> tuple[bool, str | None]:
    """Return (ok, new_hash) — persist new_hash when it isn't None."""
    try:
        ph.verify(stored_hash, password)
    except (VerificationError, InvalidHashError):   # VerifyMismatchError is a VerificationError
        return False, None
    return True, ph.hash(password) if ph.check_needs_rehash(stored_hash) else None
```

**CWE:** CWE-916, CWE-759

### Cryptography & secure randomness

Use the `cryptography` package's high-level, authenticated primitives: **AES-GCM** (`AESGCM`) with a random 96-bit nonce that is never reused with the same key, or **Fernet** when you just need "encrypt this blob". Keys come from the cloud KMS / Key Vault using envelope encryption — a data key per object or tenant, wrapped by a KMS key that never leaves the KMS (`patterns/security.md` → "Cryptography & Key Management"). No MD5 or SHA-1 for anything security-relevant, no ECB mode, no home-made schemes. Security tokens, reset codes and ids come from `secrets`, never `random`. Compare secrets and MACs with `hmac.compare_digest`. Never turn TLS verification off (`verify=False`); for a private CA pass an `ssl` context with that CA.

```python
# Wrong
digest = hashlib.md5(payload).hexdigest()                     # integrity / signature check
cipher = Cipher(algorithms.AES(key), modes.ECB())              # ECB leaks patterns, no integrity
reset_code = "".join(random.choices(string.digits, k=6))       # predictable PRNG
if received_sig == expected_sig: ...                           # timing leak
httpx.get(url, verify=False)                                   # MITM-able

# Correct
import hmac, os, secrets, ssl
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

data_key, wrapped_key = await kms.generate_data_key(...)       # envelope encryption — never a key in code/config
nonce = os.urandom(12)                                         # 96-bit, fresh for every message
stored = nonce + AESGCM(data_key).encrypt(nonce, plaintext, associated_data)   # persist wrapped_key with it

reset_code = f"{secrets.randbelow(10**6):06d}"
api_token = secrets.token_urlsafe(32)
if not hmac.compare_digest(received_sig, expected_sig):
    raise HTTPException(status_code=401)
httpx.get(url, verify=ssl.create_default_context(cafile=settings.internal_ca_path))   # or just httpx.get(url)
```

**CWE:** CWE-327, CWE-330, CWE-338, CWE-208, CWE-295

### Path traversal & file upload

Never join a user-supplied name onto a path and open it: `../` sequences, absolute paths (`base / "/etc/passwd"` *is* `/etc/passwd`) and symlinks all escape. Resolve the path, then confine it to the base directory with `is_relative_to`. For uploads: generate the stored file name yourself (the client's `filename` is display text, never a path), enforce a size limit, decide the type from the content (magic bytes; re-encode images), not the extension or the client's `Content-Type`, and store outside the web root — object storage by preference — and serve with `Content-Disposition: attachment`.

```python
# Wrong — client controls the path and the stored name
path = UPLOAD_ROOT / filename                     # "../../app/config.py" or "/etc/passwd"
return FileResponse(path)
(UPLOAD_ROOT / file.filename).write_bytes(await file.read())   # unbounded, any type, attacker's name

# Correct — confine reads to the base directory
UPLOAD_ROOT = Path(settings.upload_dir).resolve()

path = (UPLOAD_ROOT / filename).resolve()
if not path.is_relative_to(UPLOAD_ROOT) or not path.is_file():
    raise HTTPException(status_code=404)
return FileResponse(path)

# Correct — uploads: bounded read, type from content, generated name
MAX_BYTES = 5 * 1024 * 1024
SIGNATURES = {b"\x89PNG\r\n\x1a\n": ".png", b"\xff\xd8\xff": ".jpg", b"%PDF-": ".pdf"}

data = await file.read(MAX_BYTES + 1)
if len(data) > MAX_BYTES:
    raise HTTPException(status_code=413)
ext = next((e for sig, e in SIGNATURES.items() if data.startswith(sig)), None)
if ext is None:
    raise HTTPException(status_code=415)
await storage.put(f"{uuid4().hex}{ext}", data)    # outside the web root; keep file.filename as metadata only
```

The multipart body is parsed before your handler runs, so also cap the request size at the ingress / gateway — don't rely on the app server for it.

**CWE:** CWE-22, CWE-434

### Mass assignment & excessive data exposure

*(API3:2023 — Broken Object Property Level Authorization.)* Keep separate Pydantic models for what a client may **send** and what it may **see**; neither is the ORM entity. Request models declare only the fields the caller may set and reject anything else (`model_config = ConfigDict(extra="forbid")`), so `role`, `owner_id` or `is_admin` can't ride in. Never splat a raw body into an ORM constructor. Declare `response_model` (or a return type) on every endpoint so FastAPI filters the output to the public fields — never return the entity and hope.

```python
# Wrong — the client sets every column; the response leaks password_hash and internal flags
user = User(**await request.json())
session.add(user)
return user

# Correct — app/domain/users/models.py
class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")          # unknown fields → 422
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    locale: str | None = Field(default=None, max_length=10)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    display_name: str


@router.patch("/users/me", response_model=UserPublic)
async def update_me(body: UserUpdate, me: CurrentUser = Depends(get_current_user), session=Depends(get_session)):
    user = await session.scalar(select(User).where(User.id == me.id))
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)                    # only fields the request model declares
    await session.commit()
    return user                                        # filtered through UserPublic
```

**CWE:** CWE-915, CWE-213

### Rate limiting & resource consumption

*(API4:2023 — Unrestricted Resource Consumption.)* Every endpoint has a ceiling: per-caller rate limits (at the API gateway by preference; in-app with `slowapi` when there is no gateway), a request-size limit at the ingress, capped page sizes, a timeout on every outbound call, and bounded concurrency towards each dependency. `requests` has no default timeout — a stalled upstream holds a worker forever; `httpx` defaults to 5 s, but set it explicitly. With several replicas, `slowapi` needs shared storage (Redis); behind a proxy, `get_remote_address` sees the proxy unless Uvicorn trusts its forwarded headers (`--forwarded-allow-ips`) — key on the authenticated subject where you can. Register your own `RateLimitExceeded` handler if 429s must carry the shared error envelope.

```python
# Wrong — no ceiling anywhere
@router.get("/orders")
async def list_orders(limit: int = 10_000): ...
resp = requests.get(partner_url)                          # waits forever

# Correct
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, storage_uri=settings.redis_url)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@router.get("/orders", response_model=list[OrderResponse])
@limiter.limit("60/minute")                               # below the route decorator
async def list_orders(
    request: Request,                                     # slowapi needs the request argument
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
): ...


partner = httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=2.0))
partner_slots = asyncio.Semaphore(10)                     # at most 10 concurrent calls to the partner
async with partner_slots:
    resp = await partner.get(partner_url)
```

**CWE:** CWE-770, CWE-400

### CORS, CSRF & security headers

**CORS** is a browser relaxation, not a protection: allow only the origins that need it, by exact name, with FastAPI's `CORSMiddleware`. Never `allow_origins=["*"]` together with `allow_credentials=True` (Starlette then echoes the caller's origin for cookie requests, i.e. any site), and no catch-all `allow_origin_regex`. **CSRF** matters whenever authentication rides on cookies (sessions, a backend-for-frontend): set cookies `HttpOnly`, `Secure`, `SameSite=Lax` (or `Strict`), require a CSRF token on state-changing requests (Flask: Flask-WTF `CSRFProtect`; FastAPI has no built-in — use a signed double-submit token per the OWASP CSRF cheat sheet), and check `Origin` as defence in depth. Bearer-token APIs that never read cookies don't need CSRF tokens. **Headers:** HSTS, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store` on responses carrying personal or sensitive data, `frame-ancestors 'none'` for an API, and a full Content-Security-Policy on anything that serves HTML (including `/docs` — or turn the docs off outside development).

```python
# Wrong — every site may call the API with the user's cookies
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

# Correct — explicit origins, methods and headers
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,          # e.g. ["https://orders.example.com"]
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Cache-Control", "no-store")
    response.headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'")
    return response


response.set_cookie("session", session_id, httponly=True, secure=True, samesite="lax")
```

**CWE:** CWE-942, CWE-352, CWE-693

### XML external entities (XXE)

Parse untrusted XML with `defusedxml`, never with entity resolution on. Its parsers forbid entity declarations and external references by default (`forbid_entities=True`, `forbid_external=True`); add `forbid_dtd=True` when the documents never need a DTD. The standard-library parsers don't fetch external entities, but their exposure to entity-expansion ("billion laughs") depends on the Expat version — see the Python docs' "XML vulnerabilities" table. `lxml` is not covered by `defusedxml` (its `defusedxml.lxml` module is deprecated): build the parser with `resolve_entities=False, no_network=True, load_dtd=False`.

```python
# Wrong — entity expansion / external entities on attacker input
root = lxml.etree.fromstring(body, lxml.etree.XMLParser(resolve_entities=True, load_dtd=True))
doc = xml.dom.minidom.parseString(body)

# Correct
import defusedxml.ElementTree as ET
from defusedxml import DefusedXmlException

try:
    root = ET.fromstring(body, forbid_dtd=True)
except (ET.ParseError, DefusedXmlException) as exc:
    raise HTTPException(status_code=400, detail="Invalid XML") from exc
```

**CWE:** CWE-611, CWE-776

### Security logging & error handling

*(OWASP Top 10 2025 A09 Security Logging & Alerting Failures, A10 Mishandling of Exceptional Conditions.)* Log authentication failures, authorization denials, validation and rate-limit rejections and other security events as structured events with the `correlation_id` (the Logging recipe binds it), the user id and the outcome — never tokens, passwords, API keys, session ids or PII. Structured (JSON) logging escapes user data instead of letting `\n` forge log lines; never format raw input into a message string, and accept an inbound `X-Correlation-ID` only when it matches a short safe pattern (the Logging recipe's `CorrelationMiddleware` does this). **Fail closed:** an exception inside an authorization check denies the request. Never return stack traces or exception text: a catch-all exception handler logs the exception and returns the shared error envelope (RFC 9457 problem details + `error_code` + `correlation_id`, see `patterns/operational-excellence.md` and the Error Handling recipe), and `debug` is off in every deployed environment.

```python
# Wrong — fails open, logs the secret, leaks internals
try:
    allowed = await policy.can_edit(user, order)
except Exception:
    allowed = True                                         # policy service down → everyone may edit
log.info(f"login failed for {email} with password {password}")
return JSONResponse(status_code=500, content={"error": traceback.format_exc()})

# Correct
if not await policy.can_edit(user, order):                 # an exception propagates → 500, request denied
    log.warning("authz_denied", user_id=str(user.id), action="order.edit", resource_id=str(order.id))
    raise HTTPException(status_code=404)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled_error", path=request.url.path)   # stack trace to the log, not the client
    return JSONResponse(
        status_code=500,
        media_type="application/problem+json",
        content={
            "type": "about:blank",
            "title": "Internal Server Error",
            "status": 500,
            "error_code": "INTERNAL_ERROR",
            "correlation_id": getattr(request.state, "correlation_id", ""),   # Recipe: Error Handling has the full version
        },
    )
```

**CWE:** CWE-532, CWE-117, CWE-209, CWE-636

### Regular-expression DoS (ReDoS)

Python's `re` is a backtracking engine with no timeout: a pattern with nested or overlapping quantifiers (`(a+)+`, `(\w+\s?)*`) can take exponential time on a crafted string and pin a worker. On untrusted input, write patterns without nested quantifiers (Python 3.11+ also offers atomic groups `(?>...)` and possessive quantifiers `*+`), bound the input length *before* matching (Pydantic `max_length`), and never compile a user-supplied pattern with `re` — use `google-re2` (`import re2`), which matches in linear time (it doesn't support backreferences or lookaround).

```python
# Wrong — catastrophic backtracking on "aaaa…a!"; user-controlled pattern
SLUG = re.compile(r"^([a-z0-9]+-?)*$")
matches = re.findall(user_pattern, document)

# Correct — linear pattern, bounded input, RE2 for user patterns
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

class ArticleCreate(BaseModel):
    slug: str = Field(max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")   # Pydantic's default engine is Rust's linear-time regex

import re2
matches = re2.findall(user_pattern, document[:100_000])
```

**CWE:** CWE-1333

### Supply chain & dependencies

*(OWASP Top 10 2025 A03 Software Supply Chain Failures.)* Every dependency is pinned to an exact version **with hashes** in a lock file, and CI installs only from it: `pip-compile --generate-hashes` then `pip install --require-hashes -r requirements.txt`, or `uv lock` (hashes are recorded in `uv.lock`) then `uv sync --locked`. No new top-level dependency without an ADR (`agent.md §3`) — check the exact name on PyPI first (typosquats such as `jeIlyfish` and `python3-dateutil` were published to be installed by mistake), its maintainers and its activity. osv-scanner in G3-Static reads the lock file, so a dependency that isn't in it isn't scanned. Install from the organisation's package feed / proxy where one exists, and don't run `pip install` of anything at application start-up.

```text
# Wrong — requirements.txt: floating, unhashed, unscanned
fastapi
requests>=2

# Correct — requirements.txt generated by `pip-compile --generate-hashes` (or uv.lock)
fastapi==<pinned version> \
    --hash=sha256:<hash>
# CI: pip install --require-hashes -r requirements.txt     # or: uv sync --locked
```

**CWE:** CWE-1104, CWE-1357

---

## 3. Common Pitfalls

| Pitfall | Why It Hurts | Do This Instead |
|---------|-------------|-----------------|
| Sync DB calls inside async endpoints | Blocks the event loop, kills throughput | Use `asyncpg` + SQLAlchemy async session |
| Missing `Depends()` on service classes | Service is instantiated without its deps | Always use `= Depends()` in router params |
| Catching bare `Exception` in services | Swallows cancellation errors, hides bugs | Catch specific `AppError` subtypes |
| Mutable default args in Pydantic models | Shared state between requests | Use `Field(default_factory=list)` |
| No `expire_on_commit=False` in async sessions | Lazy loads fail outside session scope | Set on session factory |
| Mixing business logic into routers | Untestable, violates single responsibility | Keep routers thin, logic in services |
| Hardcoded config values | Breaks across environments | Use `pydantic-settings` everywhere |
| Workflow / evidence / status-check strings inline in `nodes/*.py` or `tools/*.py` | Blocks non-dev editing, untestable content, no env override | Load from `config/agents/` via a shared content loader; test against default pack (see `agentic-ai.md` "Content Externalization") |
| Not using `response_model` | OpenAPI schema drifts from reality | Always declare it for spec alignment |

---

## 4. Integration with the SDLC Framework

### Specs → Code
- Each approved spec's **API contract** maps 1:1 to router + Pydantic models
- `response_model` ensures the OpenAPI auto-generated schema matches the spec
- Field validators encode the business rules from spec acceptance criteria

### OpenAPI Alignment
- The contract is `docs/api/openapi.yaml` (design-first; `AGENTS.md` — every public API change updates
  it in the same PR).
- FastAPI generates the document the code serves (`app.openapi()`, served at `/openapi.json`).
- CI compares what the code serves with the contract: `oasdiff breaking` **fails** on anything that
  breaks it (a removed endpoint or field, a changed type, a new required parameter);
  `oasdiff changelog` lists every other difference for the reviewer. A plain text `diff` is not a
  check — key order and JSON-vs-YAML make it differ on identical contracts.
- Use `summary`, `description`, and `responses` kwargs for spec traceability

### Test ↔ test_preview Mapping
- Each spec's `test_preview` scenarios become `@pytest.mark.parametrize` cases
- Integration tests hit the same paths defined in the spec's endpoint table
- Coverage reports map back to spec acceptance criteria IDs

### ADR Compliance
- Alembic migrations reference ADR numbers in their docstrings
- Breaking changes trigger ADR review via CI check

### CI Integration
The shared gates do this already — the project adds nothing for it:
- **G1** (`unit_tests_python`) installs `requirementsFiles`, runs pytest with the CI-safe markers
  (`pytestMarkers`), and gates coverage on changed lines.
- **G2** (`lint_types_python`) runs Ruff on the FP rules and mypy on changed files.
- **G3-Static** runs Opengrep (SAST) and osv-scanner (dependencies, licences).

Project-side, keep the OpenAPI drift check in the build:

```yaml
# Relevant project build steps (Azure Pipelines)
- script: python -m openapi_spec_validator docs/api/openapi.yaml
- script: python -c "from app.main import app; import json; print(json.dumps(app.openapi()))" > openapi.json
- script: oasdiff breaking docs/api/openapi.yaml openapi.json --fail-on ERR
```
