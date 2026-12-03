# TypeScript Backend Guidelines (Node.js / NestJS / Express)

> **When does Cody load this?** Whenever an approved spec targets a Node.js/TypeScript backend. NestJS is the default for structured services; Express is used for lightweight APIs or existing codebases.
>
> **Targets (minimums):** Node.js 24 LTS (22 is in maintenance LTS and still accepted; 20 is end-of-life) · NestJS 12.

---

## 1. Canonical Folder Structure

### NestJS

```
src/
├── main.ts                          # Bootstrap; calls configureApp()
├── app.setup.ts                     # Global pipes + exception filter (shared with e2e tests)
├── app.module.ts                    # Root module
├── config/
│   ├── config.module.ts
│   ├── app.config.ts                # Validated config schema
│   └── database.config.ts
├── common/
│   ├── decorators/
│   │   └── current-user.decorator.ts
│   ├── filters/
│   │   └── all-exceptions.filter.ts
│   ├── guards/
│   │   └── jwt-auth.guard.ts
│   ├── interceptors/
│   │   ├── logging.interceptor.ts
│   │   └── correlation.interceptor.ts
│   ├── pipes/
│   │   └── validation.pipe.ts
│   └── dto/
│       └── paginated-response.dto.ts
├── modules/
│   └── orders/
│       ├── orders.module.ts
│       ├── orders.controller.ts
│       ├── orders.service.ts
│       ├── orders.repository.ts
│       ├── dto/
│       │   ├── create-order.dto.ts
│       │   └── order-response.dto.ts
│       ├── entities/
│       │   ├── order.entity.ts
│       │   └── order-line.entity.ts
│       └── exceptions/
│           └── insufficient-stock.exception.ts
├── database/
│   ├── migrations/
│   │   └── 1705300000-CreateOrders.ts
│   └── data-source.ts
└── test/
    ├── app.e2e-spec.ts
    └── orders/
        ├── orders.controller.spec.ts
        └── orders.service.spec.ts
```

### Express (lightweight)

```
src/
├── index.ts                         # Express app setup
├── config.ts                        # Env + Zod validation
├── middleware/
│   ├── error-handler.ts
│   ├── correlation.ts
│   └── auth.ts
├── routes/
│   ├── index.ts                     # Route registry
│   └── orders.route.ts
├── services/
│   └── order.service.ts
├── repositories/
│   └── order.repository.ts
├── models/
│   ├── order.model.ts               # Prisma or TypeORM entity
│   └── dto/
│       ├── create-order.dto.ts
│       └── order-response.dto.ts
├── errors/
│   ├── app-error.ts
│   └── not-found.error.ts
├── utils/
│   └── logger.ts                    # Pino instance
└── __tests__/
    ├── orders.route.test.ts
    └── order.service.test.ts
```

---

## 2. Recipes

### Recipe: New Endpoint (NestJS)

**Step 1 — Define DTOs**

```typescript
// modules/orders/dto/create-order.dto.ts
import { Type } from 'class-transformer';
import {
  ArrayMinSize,
  IsNotEmpty,
  IsNumber,
  IsPositive,
  IsUUID,
  Min,
  ValidateNested,
} from 'class-validator';

export class OrderLineDto {
  @IsUUID()
  productId: string;

  @IsPositive()
  quantity: number;

  @IsNumber({ maxDecimalPlaces: 2 })
  @Min(0)
  unitPrice: number;
}

export class CreateOrderDto {
  @IsUUID()
  customerId: string;

  @ValidateNested({ each: true })
  @ArrayMinSize(1)
  @Type(() => OrderLineDto)
  lines: OrderLineDto[];
}
```

```typescript
// modules/orders/dto/order-response.dto.ts
import { Exclude, Expose, Type } from 'class-transformer';

export class OrderResponseDto {
  @Expose()
  id: string;

  @Expose()
  customerId: string;

  @Expose()
  total: number;

  @Expose()
  status: string;

  @Expose()
  @Type(() => Date)
  createdAt: Date;
}
```

**Step 2 — Create the controller**

```typescript
// modules/orders/orders.controller.ts
import {
  Body,
  Controller,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  ParseUUIDPipe,
  Post,
} from '@nestjs/common';
import { ApiCreatedResponse, ApiNotFoundResponse, ApiTags } from '@nestjs/swagger';
import { CreateOrderDto } from './dto/create-order.dto';
import { OrderResponseDto } from './dto/order-response.dto';
import { OrdersService } from './orders.service';

@ApiTags('orders')
@Controller('api/v1/orders')
export class OrdersController {
  constructor(private readonly ordersService: OrdersService) {}

  @Post()
  @HttpCode(HttpStatus.CREATED)
  @ApiCreatedResponse({ type: OrderResponseDto })
  async create(@Body() dto: CreateOrderDto): Promise<OrderResponseDto> {
    return this.ordersService.create(dto);
  }

  @Get(':id')
  @ApiNotFoundResponse({ description: 'Order not found' })
  async findOne(@Param('id', ParseUUIDPipe) id: string): Promise<OrderResponseDto> {
    return this.ordersService.findById(id);
  }
}
```

**Step 3 — Register the module**

```typescript
// modules/orders/orders.module.ts
import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { Order } from './entities/order.entity';
import { OrderLine } from './entities/order-line.entity';
import { OrdersController } from './orders.controller';
import { OrdersRepository } from './orders.repository';
import { OrdersService } from './orders.service';

@Module({
  imports: [TypeOrmModule.forFeature([Order, OrderLine])],
  controllers: [OrdersController],
  providers: [OrdersService, OrdersRepository],
  exports: [OrdersService],
})
export class OrdersModule {}
```

---

### Recipe: New Endpoint (Express)

```typescript
// routes/orders.route.ts
import { Router, Request, Response, NextFunction } from 'express';
import { OrderService } from '../services/order.service';
import { CreateOrderDto } from '../models/dto/create-order.dto';
import { validate } from '../middleware/validate';
import { asyncHandler } from '../middleware/async-handler';

const router = Router();
const orderService = new OrderService();

router.post(
  '/',
  validate(CreateOrderDto),
  asyncHandler(async (req: Request, res: Response) => {
    const order = await orderService.create(req.body);
    res.status(201).json(order);
  })
);

router.get(
  '/:id',
  asyncHandler(async (req: Request, res: Response) => {
    const order = await orderService.findById(req.params.id);
    res.json(order);
  })
);

export { router as ordersRouter };
```

```typescript
// middleware/async-handler.ts
import { Request, Response, NextFunction, RequestHandler } from 'express';

export function asyncHandler(
  fn: (req: Request, res: Response, next: NextFunction) => Promise<void>
): RequestHandler {
  return (req, res, next) => {
    Promise.resolve(fn(req, res, next)).catch(next);
  };
}
```

---

### Recipe: New Service / Domain Logic

```typescript
// modules/orders/orders.service.ts (NestJS)
import { Injectable, Logger } from '@nestjs/common';
import { plainToInstance } from 'class-transformer';
import { CreateOrderDto } from './dto/create-order.dto';
import { OrderResponseDto } from './dto/order-response.dto';
import { OrdersRepository } from './orders.repository';
import { InsufficientStockException } from './exceptions/insufficient-stock.exception';
import { NotFoundException } from '@nestjs/common';

@Injectable()
export class OrdersService {
  private readonly logger = new Logger(OrdersService.name);

  constructor(private readonly repository: OrdersRepository) {}

  async create(dto: CreateOrderDto): Promise<OrderResponseDto> {
    this.logger.log(`Creating order for customer=${dto.customerId}`);

    const hasStock = await this.repository.checkStock(dto.lines);
    if (!hasStock) {
      throw new InsufficientStockException();
    }

    const order = await this.repository.create(dto);
    this.logger.log(`Order created id=${order.id}`);

    return plainToInstance(OrderResponseDto, order, {
      excludeExtraneousValues: true,
    });
  }

  async findById(id: string): Promise<OrderResponseDto> {
    const order = await this.repository.findById(id);
    if (!order) {
      throw new NotFoundException(`Order with id ${id} not found`);
    }
    return plainToInstance(OrderResponseDto, order, {
      excludeExtraneousValues: true,
    });
  }
}
```

---

### Recipe: New Data Model / Entity (TypeORM)

```typescript
// modules/orders/entities/order.entity.ts
import {
  Column,
  CreateDateColumn,
  Entity,
  OneToMany,
  PrimaryGeneratedColumn,
  UpdateDateColumn,
} from 'typeorm';
import { OrderLine } from './order-line.entity';

export enum OrderStatus {
  PENDING = 'pending',
  CONFIRMED = 'confirmed',
  SHIPPED = 'shipped',
  CANCELLED = 'cancelled',
}

@Entity('orders')
export class Order {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  customerId: string;

  @Column({ type: 'enum', enum: OrderStatus, default: OrderStatus.PENDING })
  status: OrderStatus;

  @OneToMany(() => OrderLine, (line) => line.order, { cascade: true, eager: true })
  lines: OrderLine[];

  @CreateDateColumn()
  createdAt: Date;

  @UpdateDateColumn()
  updatedAt: Date;

  get total(): number {
    return this.lines.reduce((sum, line) => sum + line.subtotal, 0);
  }
}
```

```typescript
// modules/orders/entities/order-line.entity.ts
import { Column, Entity, ManyToOne, PrimaryGeneratedColumn } from 'typeorm';
import { Order } from './order.entity';

@Entity('order_lines')
export class OrderLine {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  productId: string;

  @Column('int')
  quantity: number;

  @Column('decimal', { precision: 10, scale: 2 })
  unitPrice: number;

  @ManyToOne(() => Order, (order) => order.lines, { onDelete: 'CASCADE' })
  order: Order;

  get subtotal(): number {
    return this.quantity * this.unitPrice;
  }
}
```

**Alternative: Prisma schema**

```prisma
// prisma/schema.prisma
model Order {
  id         String      @id @default(uuid())
  customerId String      @map("customer_id")
  status     OrderStatus @default(PENDING)
  lines      OrderLine[]
  createdAt  DateTime    @default(now()) @map("created_at")
  updatedAt  DateTime    @updatedAt @map("updated_at")

  @@index([customerId])
  @@map("orders")
}

model OrderLine {
  id        String @id @default(uuid())
  orderId   String @map("order_id")
  productId String @map("product_id")
  quantity  Int
  unitPrice Decimal @map("unit_price") @db.Decimal(10, 2)
  order     Order   @relation(fields: [orderId], references: [id], onDelete: Cascade)

  @@map("order_lines")
}

enum OrderStatus {
  PENDING
  CONFIRMED
  SHIPPED
  CANCELLED
}
```

**TypeORM migration:**

```typescript
// database/migrations/1705300000-CreateOrders.ts
import { MigrationInterface, QueryRunner } from 'typeorm';

export class CreateOrders1705300000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      CREATE TYPE order_status AS ENUM ('pending', 'confirmed', 'shipped', 'cancelled');

      CREATE TABLE orders (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        customer_id UUID NOT NULL,
        status order_status NOT NULL DEFAULT 'pending',
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
      );

      CREATE INDEX idx_orders_customer ON orders(customer_id);

      CREATE TABLE order_lines (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
        product_id UUID NOT NULL,
        quantity INT NOT NULL CHECK (quantity > 0),
        unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0)
      );
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`DROP TABLE order_lines`);
    await queryRunner.query(`DROP TABLE orders`);
    await queryRunner.query(`DROP TYPE order_status`);
  }
}
```

---

### Recipe: Error Handling

Every 4xx/5xx is the pack's shared error envelope (`patterns/operational-excellence.md` → "Shared
Error Model"): RFC 9457 Problem Details (`type`, `title`, `status`, `detail`, `instance`) plus a stable
`error_code`, the `correlation_id`, and `errors[]` for validation failures, sent as
`application/problem+json`. Expected errors carry their code; unexpected exceptions become a generic
500 — logged with the stack trace, never echoed to the client. On NestJS 12, built-in and custom
`HttpException`s take an `errorCode` option, which Nest serializes into the exception's response
body; the filter reads it from there.

```typescript
// common/errors/problem.ts — the shared envelope
export interface ProblemDetails {
  type: string;            // RFC 9457 type URI ('about:blank' when there is no problem-type page)
  title: string;           // short, human-readable summary for the status
  status: number;
  detail?: string;         // safe, caller-facing explanation — never internals
  instance: string;        // request path
  error_code: string;      // stable machine code, e.g. 'INSUFFICIENT_STOCK'
  correlation_id: string;
  errors?: { field: string; message: string; code: string }[];   // validation failures
}
```

```typescript
// common/exceptions/validation-failed.exception.ts — what ValidationPipe throws (see app.setup.ts)
import { BadRequestException } from '@nestjs/common';
import type { ValidationError } from 'class-validator';

type FieldError = { field: string; message: string; code: string };

export class ValidationFailedException extends BadRequestException {
  readonly errors: FieldError[];

  constructor(validationErrors: ValidationError[]) {
    super('Request validation failed', { errorCode: 'VALIDATION_FAILED' });
    this.errors = flatten(validationErrors);
  }
}

function flatten(errors: ValidationError[], parent = ''): FieldError[] {
  return errors.flatMap((e) => {
    const field = parent ? `${parent}.${e.property}` : e.property;
    const own = Object.entries(e.constraints ?? {}).map(([code, message]) => ({ field, message, code }));
    return [...own, ...flatten(e.children ?? [], field)];
  });
}
```

```typescript
// common/filters/all-exceptions.filter.ts (NestJS)
import { ArgumentsHost, Catch, ExceptionFilter, HttpException, HttpStatus, Logger } from '@nestjs/common';
import { randomUUID } from 'node:crypto';
import { STATUS_CODES } from 'node:http';
import type { Request, Response } from 'express';
import type { ProblemDetails } from '../errors/problem';
import { ValidationFailedException } from '../exceptions/validation-failed.exception';

@Catch()
export class AllExceptionsFilter implements ExceptionFilter {
  private readonly logger = new Logger(AllExceptionsFilter.name);

  catch(exception: unknown, host: ArgumentsHost): void {
    const ctx = host.switchToHttp();
    const request = ctx.getRequest<Request>();
    const response = ctx.getResponse<Response>();
    const correlationId = String(request.headers['x-correlation-id'] ?? randomUUID());
    const known = exception instanceof HttpException && exception.getStatus() < 500 ? exception : undefined;
    const status = known ? known.getStatus() : HttpStatus.INTERNAL_SERVER_ERROR;

    const problem: ProblemDetails = {
      type: 'about:blank',
      title: STATUS_CODES[status] ?? 'Error',      // 'Bad Request', 'Conflict', ...
      status,
      instance: request.path,
      error_code: 'INTERNAL_ERROR',
      correlation_id: correlationId,
    };

    if (known) {
      const body = known.getResponse();       // NestJS 12 serializes `errorCode` into this body
      problem.detail = known.message;         // 4xx messages are written by us, for the caller
      problem.error_code =
        typeof body === 'object' && body !== null && 'errorCode' in body ? String(body.errorCode) : `HTTP_${status}`;
      if (known instanceof ValidationFailedException) problem.errors = known.errors;
      this.logger.warn(`${status} ${problem.error_code} ${request.method} ${request.path} [${correlationId}]`);
    } else {
      // Unexpected error or a 5xx: full detail to the log, nothing internal to the client
      this.logger.error(
        `Unhandled exception [${correlationId}]`,
        exception instanceof Error ? exception.stack : String(exception),
      );
    }

    response.status(status).type('application/problem+json').json(problem);
  }
}
```

```typescript
// app.setup.ts — one place for global pipes/filters, used by main.ts AND the e2e tests
import { INestApplication, ValidationPipe } from '@nestjs/common';
import { AllExceptionsFilter } from './common/filters/all-exceptions.filter';
import { ValidationFailedException } from './common/exceptions/validation-failed.exception';

export function configureApp(app: INestApplication): void {
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
      exceptionFactory: (errors) => new ValidationFailedException(errors),
    }),
  );
  app.useGlobalFilters(new AllExceptionsFilter());
}
```

```typescript
// modules/orders/exceptions/insufficient-stock.exception.ts
import { ConflictException } from '@nestjs/common';

export class InsufficientStockException extends ConflictException {
  constructor() {
    // Caller-facing text only — no ids or internals in `detail`
    super('Not enough stock to fulfil this order', { errorCode: 'INSUFFICIENT_STOCK' });
  }
}
```

**Express error handler:**

```typescript
// errors/app-error.ts
export class AppError extends Error {
  constructor(
    readonly statusCode: number,
    readonly errorCode: string,   // stable machine code
    message: string,              // caller-facing detail
  ) {
    super(message);
  }
}
```

```typescript
// middleware/error-handler.ts — registered last: app.use(errorHandler)
import type { NextFunction, Request, Response } from 'express';
import { randomUUID } from 'node:crypto';
import { STATUS_CODES } from 'node:http';
import { ZodError } from 'zod';
import { AppError } from '../errors/app-error';
import { logger } from '../utils/logger';

export function errorHandler(err: unknown, req: Request, res: Response, _next: NextFunction): void {
  const correlationId = String(req.headers['x-correlation-id'] ?? randomUUID());
  const send = (status: number, body: { error_code: string; detail: string; errors?: object[] }) => {
    res.status(status).type('application/problem+json').json({
      type: 'about:blank',
      title: STATUS_CODES[status],
      status,
      instance: req.path,
      correlation_id: correlationId,
      ...body,
    });
  };

  if (err instanceof ZodError) {
    logger.warn({ path: req.path, correlationId }, 'Validation failed');
    send(400, {
      error_code: 'VALIDATION_FAILED',
      detail: 'Request validation failed',
      errors: err.issues.map((i) => ({ field: i.path.join('.'), message: i.message, code: i.code })),
    });
    return;
  }
  if (err instanceof AppError && err.statusCode < 500) {
    logger.warn({ errorCode: err.errorCode, path: req.path, correlationId }, 'Application error');
    send(err.statusCode, { error_code: err.errorCode, detail: err.message });
    return;
  }

  logger.error({ err, path: req.path, correlationId }, 'Unhandled error');   // the stack stays in the log
  send(500, { error_code: 'INTERNAL_ERROR', detail: 'An unexpected error occurred' });
}
```

---

### Recipe: Logging

```typescript
// utils/logger.ts (Pino — shared pattern)
import pino from 'pino';

export const logger = pino({
  level: process.env.LOG_LEVEL ?? 'info',
  transport:
    process.env.NODE_ENV === 'development'
      ? { target: 'pino-pretty', options: { colorize: true } }
      : undefined,
  formatters: {
    level: (label) => ({ level: label }),
  },
  redact: ['req.headers.authorization', 'body.password'],
});
```

```typescript
// common/interceptors/logging.interceptor.ts (NestJS)
import {
  CallHandler,
  ExecutionContext,
  Injectable,
  Logger,
  NestInterceptor,
} from '@nestjs/common';
import { Observable, tap } from 'rxjs';
import { Request } from 'express';

@Injectable()
export class LoggingInterceptor implements NestInterceptor {
  private readonly logger = new Logger('HTTP');

  intercept(context: ExecutionContext, next: CallHandler): Observable<unknown> {
    const request = context.switchToHttp().getRequest<Request>();
    const { method, url } = request;
    const startTime = Date.now();

    return next.handle().pipe(
      tap(() => {
        const response = context.switchToHttp().getResponse();
        const duration = Date.now() - startTime;
        this.logger.log(
          `${method} ${url} ${response.statusCode} ${duration}ms`
        );
      })
    );
  }
}
```

---

### Recipe: Configuration

```typescript
// config/app.config.ts (NestJS with Joi >= 18 — NestJS 12 recommends zod for new projects)
import { registerAs } from '@nestjs/config';
import * as Joi from 'joi';

export const appConfigSchema = Joi.object({
  NODE_ENV: Joi.string().valid('development', 'production', 'test').default('development'),
  PORT: Joi.number().default(3000),
  DATABASE_URL: Joi.string().uri().required(),
  // Resource server: this service validates the IdP's access tokens and never mints user tokens,
  // so there is no JWT_SECRET (see Security-sensitive patterns → Authentication & token validation).
  OIDC_ISSUER: Joi.string().uri().required(),     // must equal the token's `iss` exactly
  OIDC_AUDIENCE: Joi.string().required(),         // this API's identifier, checked against `aud`
  OIDC_JWKS_URI: Joi.string().uri().required(),   // the IdP's public signing keys
  REDIS_URL: Joi.string().uri().default('redis://localhost:6379'),
  LOG_LEVEL: Joi.string().valid('debug', 'info', 'warn', 'error').default('info'),
});

export const appConfig = registerAs('app', () => ({
  env: process.env.NODE_ENV,
  port: parseInt(process.env.PORT!, 10),
  databaseUrl: process.env.DATABASE_URL,
  auth: {
    issuer: process.env.OIDC_ISSUER,
    audience: process.env.OIDC_AUDIENCE,
    jwksUri: process.env.OIDC_JWKS_URI,
  },
  redis: { url: process.env.REDIS_URL },
  logLevel: process.env.LOG_LEVEL,
}));
```

```typescript
// config/config.module.ts
import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { appConfig, appConfigSchema } from './app.config';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      load: [appConfig],
      validationSchema: appConfigSchema,
      // NestJS 12: Joi settings go under libraryOptions (Joi >= 18). Defaults stay
      // allowUnknown: true, abortEarly: false; this fails boot on the first bad value.
      validationOptions: { libraryOptions: { abortEarly: true } },
    }),
  ],
})
export class AppConfigModule {}
```

**Express config (Zod):**

```typescript
// config.ts (Express with Zod)
import { z } from 'zod';
import 'dotenv/config';

const envSchema = z.object({
  NODE_ENV: z.enum(['development', 'production', 'test']).default('development'),
  PORT: z.coerce.number().default(3000),
  DATABASE_URL: z.string().url(),
  OIDC_ISSUER: z.string().url(),     // resource server: validate the IdP's tokens, no JWT_SECRET
  OIDC_AUDIENCE: z.string().min(1),
  OIDC_JWKS_URI: z.string().url(),
  LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
});

export const config = envSchema.parse(process.env);
export type Config = z.infer<typeof envSchema>;
```

---

### Recipe: Testing

**Unit test (NestJS service):**

```typescript
// test/orders/orders.service.spec.ts
import { Test } from '@nestjs/testing';
import { OrdersService } from '../../src/modules/orders/orders.service';
import { OrdersRepository } from '../../src/modules/orders/orders.repository';
import { InsufficientStockException } from '../../src/modules/orders/exceptions/insufficient-stock.exception';
import { CreateOrderDto } from '../../src/modules/orders/dto/create-order.dto';

describe('OrdersService', () => {
  let service: OrdersService;
  let repository: jest.Mocked<OrdersRepository>;

  beforeEach(async () => {
    const module = await Test.createTestingModule({
      providers: [
        OrdersService,
        {
          provide: OrdersRepository,
          useValue: {
            checkStock: jest.fn(),
            create: jest.fn(),
            findById: jest.fn(),
          },
        },
      ],
    }).compile();

    service = module.get(OrdersService);
    repository = module.get(OrdersRepository);
  });

  describe('create', () => {
    const dto: CreateOrderDto = {
      customerId: '550e8400-e29b-41d4-a716-446655440000',
      lines: [
        { productId: '550e8400-e29b-41d4-a716-446655440001', quantity: 2, unitPrice: 19.99 },
      ],
    };

    it('throws InsufficientStockException when stock unavailable', async () => {
      repository.checkStock.mockResolvedValue(false);
      await expect(service.create(dto)).rejects.toThrow(InsufficientStockException);
    });

    it('creates order and returns response', async () => {
      repository.checkStock.mockResolvedValue(true);
      repository.create.mockResolvedValue({
        id: 'order-1',
        customerId: dto.customerId,
        status: 'pending',
        total: 39.98,
        createdAt: new Date(),
        lines: [],
      } as any);

      const result = await service.create(dto);
      expect(result.id).toBe('order-1');
      expect(result.status).toBe('pending');
    });
  });
});
```

**E2E test with supertest:**

```typescript
// test/app.e2e-spec.ts
import { Test } from '@nestjs/testing';
import { ExecutionContext, INestApplication } from '@nestjs/common';
import * as request from 'supertest';
import { AppModule } from '../src/app.module';
import { configureApp } from '../src/app.setup';
import { JwtAuthGuard } from '../src/common/guards/jwt-auth.guard';
import { DataSource } from 'typeorm';

describe('Orders (e2e)', () => {
  let app: INestApplication;
  let dataSource: DataSource;

  beforeAll(async () => {
    const moduleRef = await Test.createTestingModule({
      imports: [AppModule],
    })
      // No IdP in CI: replace the token check with a fixed test user. The guard itself is unit-tested
      // separately (valid / expired / wrong-audience / unsigned tokens).
      .overrideProvider(JwtAuthGuard)
      .useValue({
        canActivate: (ctx: ExecutionContext) => {
          ctx.switchToHttp().getRequest().user = { sub: 'test-user' };
          return true;
        },
      })
      .compile();

    app = moduleRef.createNestApplication();
    configureApp(app);   // same pipes and filter as main.ts, so the error envelope is what production sends
    await app.init();
    dataSource = moduleRef.get(DataSource);
  });

  afterAll(async () => {
    await dataSource.destroy();
    await app.close();
  });

  afterEach(async () => {
    await dataSource.query('TRUNCATE orders, order_lines CASCADE');
  });

  describe('POST /api/v1/orders', () => {
    it('returns 201 with valid order', () => {
      return request(app.getHttpServer())
        .post('/api/v1/orders')
        .send({
          customerId: '550e8400-e29b-41d4-a716-446655440000',
          lines: [
            { productId: '550e8400-e29b-41d4-a716-446655440001', quantity: 2, unitPrice: 19.99 },
          ],
        })
        .expect(201)
        .expect((res) => {
          expect(res.body.id).toBeDefined();
          expect(res.body.status).toBe('pending');
        });
    });

    it('returns 400 with empty lines', () => {
      return request(app.getHttpServer())
        .post('/api/v1/orders')
        .send({ customerId: '550e8400-e29b-41d4-a716-446655440000', lines: [] })
        .expect(400)
        .expect('Content-Type', /application\/problem\+json/)
        .expect((res) => {
          expect(res.body.error_code).toBe('VALIDATION_FAILED');
          expect(res.body.errors).toEqual(expect.arrayContaining([expect.objectContaining({ field: 'lines' })]));
          expect(res.body.correlation_id).toBeDefined();
        });
    });
  });

  describe('GET /api/v1/orders/:id', () => {
    it('returns 404 for non-existent order', () => {
      return request(app.getHttpServer())
        .get('/api/v1/orders/550e8400-e29b-41d4-a716-446655440099')
        .expect(404)
        .expect((res) => {
          expect(res.body.status).toBe(404);
          expect(res.body.error_code).toBeDefined();   // the spec's code for this case, e.g. 'ORDER_NOT_FOUND'
          expect(res.body.stack).toBeUndefined();
        });
    });
  });
});
```

---

## Security-sensitive patterns

Write these idioms correctly the first time — insecure versions of them are among the most common (and most damaging) defects in Node/Express/NestJS services. These are the *write-it-right-the-first-time* counterpart to the review-time checks in the `sdlc-review-security` skill (OWASP/CWE) — same CWE vocabulary, no duplication: this section says how to write it, that skill says how to find it when it wasn't.

### Secure coding approach

**Baseline.** Code is written to **OWASP ASVS 5.0 Level 2** by default — Level 3 when the project
records it in `agent.md §12.5` (`asvs_level`) — plus whatever the spec's `security` block adds. The
review lens is the **OWASP Top 10 2025** and the **OWASP API Security Top 10 2023**; the CWE tags
below are the shared vocabulary with the `sdlc-review-security` skill.

**Principles**

1. **Validate at the boundary, deny by default.** Every request body, param, query and header goes
   through a schema (global `ValidationPipe` / zod) before it reaches a service; every route is
   authenticated unless explicitly marked `@Public()`.
2. **Use the framework's security pieces, don't hand-roll them.** Guards, `helmet`, `enableCors`,
   the throttler, the CSRF protection and the validation pipe exist and are tested — a home-made
   middleware for the same job is a finding.
3. **Never own crypto or tokens.** Sign-in, token issuing and password storage belong to the IdP;
   this service *validates* the IdP's tokens. Encryption uses `node:crypto` AEAD with keys from KMS —
   no custom algorithms, no hand-built JWT parsing.
4. **Least privilege.** Scope every query to the caller, give the DB user only the grants it needs,
   run the container as non-root. Node's **permission model** (`node --permission
   --allow-fs-read=… --allow-fs-write=…`; stable since Node 22.13 / 23.5, so on both LTS lines) can
   restrict file-system, child-process and worker access as defence in depth — it is a "seat belt",
   not a sandbox against malicious code, and network restriction (`--allow-net`) is only in Node 25+
   (active development), not in the 22/24 LTS lines.
5. **Fail closed.** An auth, validation or policy check that errors denies the request; an unknown
   process state (uncaught exception) exits and lets the orchestrator restart.
6. **Secrets come from the secret store at runtime.** Never in source, `.env` files in git, images or
   logs; validated at boot so a missing one fails startup, not the first request.
7. **Log security events, never secrets or PII.** Sign-in failures, authorization denials, rate-limit
   hits and validation rejects are logged as structured fields with the correlation id; tokens,
   cookies and passwords are redacted.

**Concern → use this**

| Concern | Use this (Node / NestJS built-in or standard package) |
|---------|--------------------------------------------------------|
| Input validation | Global `ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true })` + class-validator DTOs (Nest 12 also offers `StandardSchemaValidationPipe`); Express: zod `.parse()` |
| Authentication (resource server) | `jose` `createRemoteJWKSet` + `jwtVerify` in a global guard; or `passport-jwt` with `jwks-rsa`'s `passportJwtSecret` |
| Authorization | Nest guards / Express middleware for roles and scopes + owner-scoped repository queries |
| Password storage (only if the IdP can't own it) | `argon2` (Argon2id); fallback `crypto.scrypt` |
| Encryption at rest / secure random | `node:crypto` `aes-256-gcm` with a KMS data key; `randomBytes` / `randomUUID` / `randomInt` |
| Constant-time compare | `crypto.timingSafeEqual` |
| Security headers | `helmet()` |
| CORS | `app.enableCors({ origin: [...] })` / `cors` with an explicit origin list |
| CSRF (cookie-authenticated apps) | NestJS ≥ 12.1 `app.enableCsrfProtection()`; Express / older Nest: `csrf-csrf` |
| Rate limiting | `@nestjs/throttler`; Express: `express-rate-limit` (shared store when scaled out) |
| Request size / timeouts | `app.useBodyParser('json', { limit })` / `express.json({ limit })`; `AbortSignal.timeout()` on outbound calls |
| Outbound HTTP to caller-supplied URLs | Allowlist + `redirect: 'error'` + connect-time private-address check (see **SSRF**) |
| File uploads | `FileInterceptor` with multer `limits` + `ParseFilePipe` (`MaxFileSizeValidator`, `FileTypeValidator`) |
| Logging | pino (or `nestjs-pino`) with `redact` |
| Error responses | One global exception filter → the shared RFC 9457 envelope (`patterns/operational-excellence.md`) |
| SQL / NoSQL | Prisma / TypeORM parameter binding; coerce Mongo filter values |
| Secrets | `@nestjs/config` / zod-validated `process.env`, populated from the secret store (Key Vault, Secrets Manager) |

**What the gates catch for Node — and what only review catches**

| Gate | Tool | Catches |
|------|------|---------|
| G1 | gitleaks | Secrets committed to the repo (FP-05 secrets) |
| G2 | ESLint (project config) + `no-console` | `console.log` as production logging (FP-02), plus whatever security rules the project config enables |
| G2 | ESLint `@typescript-eslint/no-explicit-any` | `any` without a `// reason:` comment (FP-04) — untyped input that skips validation |
| G2 | `tsc --noEmit` | Type errors, including DTO/response-shape drift |
| G3-Static | Opengrep (SAST) | Hard-coded URLs, ports, secrets (FP-05); SQL string concatenation (FP-10); injection / `eval` / `child_process` patterns its rules cover |
| G3-Static | osv-scanner | Known CVEs in `package-lock.json` / `pnpm-lock.yaml` / `yarn.lock`; licence policy |
| G3-Deploy | ZAP | Missing security headers, CORS/cookie misconfiguration, some injection on the running app |
| **Review only** | the `sdlc-review-security` skill | Access control and IDOR, business-logic abuse, SSRF *intent* (is the URL caller-controlled?), crypto and token choices, mass assignment, what is logged, fail-open error paths |

**References:** [OWASP ASVS 5.0](https://owasp.org/asvs) ·
[OWASP Top 10 2025](https://owasp.org/Top10/2025/) ·
[OWASP API Security Top 10 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) ·
[OWASP Node.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nodejs_Security_Cheat_Sheet.html) ·
[OWASP NodeJS Docker Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/NodeJS_Docker_Cheat_Sheet.html) (container image) ·
[Node.js — Security Best Practices](https://nodejs.org/learn/getting-started/security-best-practices) ·
[Node.js — Permissions](https://nodejs.org/api/permissions.html) ·
[NestJS — Security](https://docs.nestjs.com/security/authentication)

### SQL / NoSQL injection

Never build queries by string concatenation and never pass a raw request object straight into a Mongo filter. Use parameterized queries or the ORM so user data is always bound, and coerce Mongo query values to their expected primitive type.

```typescript
// Wrong — user input concatenated into SQL; raw object into a Mongo filter
db.query(`SELECT * FROM users WHERE email = '${email}'`);
User.find({ email: req.body.email }); // { $ne: null } bypasses the check

// Correct — parameter binding (Prisma / TypeORM) and a coerced scalar
prisma.user.findUnique({ where: { email } });
User.find({ email: String(req.body.email) });
```

**CWE:** CWE-89, CWE-943

### OS command injection

Never interpolate untrusted input into a shell string. Avoid `child_process.exec`; use `execFile`/`spawn` with an argument array so the shell never re-parses the input.

```typescript
// Wrong — shell parses attacker-controlled input
exec(`convert ${filename} out.png`);

// Correct — argument array, no shell
execFile('convert', [filename, 'out.png']);
```

**CWE:** CWE-78

### Broken access control / IDOR

Put an auth guard/middleware in front of protected routes and scope every resource lookup to the authenticated caller. An id from the request is not proof of ownership — filter by owner, don't just fetch by id.

```typescript
// Wrong — any authenticated user can read any order
const order = await orderRepo.findOne({ where: { id } });

// Correct — lookup constrained to the caller
const order = await orderRepo.findOne({ where: { id, ownerId: user.id } });
if (!order) throw new NotFoundException();
```

**CWE:** CWE-639, CWE-862

### Secrets handling

Never hard-code keys, passwords, or connection strings. Read them from `process.env` or a secret store at runtime, and never commit `.env`.

```typescript
// Wrong — secret baked into source
const stripeKey = 'sk_live_51H8x…';

// Correct — from environment / secret store (validated at boot)
const stripeKey = process.env.STRIPE_KEY;
if (!stripeKey) throw new Error('STRIPE_KEY is not set');
```

**CWE:** CWE-798

### SSRF

Any URL supplied by the caller and fetched server-side must pass an allowlist of schemes and host
*names* — and that alone is not enough: `fetch` **follows redirects by default** (an allowed host can
302 to `http://169.254.169.254/`), and an allowed name can **resolve to a private address**. So:
refuse redirects (`redirect: 'error'`, or `'manual'` and re-run the same checks on every `Location`),
resolve the name and reject private / loopback / link-local / metadata addresses, and bound the call
with a timeout.

```typescript
// Wrong — server fetches whatever URL the user supplies
const resp = await fetch(userUrl);

// Also wrong — host allowlisted, but redirects are followed and the IP is never checked
const { protocol, hostname } = new URL(userUrl);
if (protocol === 'https:' && ALLOWED_HOSTS.has(hostname)) await fetch(userUrl);

// Correct — allowlist, resolve every address, refuse redirects, time out
import { BlockList, isIPv6 } from 'node:net';
import { lookup } from 'node:dns/promises';

const PRIVATE = new BlockList();
for (const [net, prefix] of [['0.0.0.0', 8], ['10.0.0.0', 8], ['100.64.0.0', 10], ['127.0.0.0', 8],
  ['169.254.0.0', 16], ['172.16.0.0', 12], ['192.168.0.0', 16]] as const) PRIVATE.addSubnet(net, prefix, 'ipv4');
for (const [net, prefix] of [['::', 128], ['::1', 128], ['fc00::', 7], ['fe80::', 10]] as const)
  PRIVATE.addSubnet(net, prefix, 'ipv6');
// check() with 'ipv6' also matches IPv4-mapped addresses (::ffff:127.0.0.1) against the IPv4 rules
const isBlocked = (ip: string) => PRIVATE.check(ip, isIPv6(ip) ? 'ipv6' : 'ipv4');

async function fetchAllowed(raw: string): Promise<Response> {
  const url = new URL(raw);
  if (url.protocol !== 'https:' || !ALLOWED_HOSTS.has(url.hostname)) {   // names only, no IP literals
    throw new BadRequestException('URL not permitted');
  }
  const addresses = await lookup(url.hostname, { all: true });          // every A/AAAA record
  if (addresses.some((a) => isBlocked(a.address))) throw new BadRequestException('URL not permitted');
  return fetch(url, { redirect: 'error', signal: AbortSignal.timeout(5_000) });
}
```

**The DNS-rebinding window.** The check above resolves the name, then `fetch` resolves it *again*
when it connects — a hostile DNS server with a zero TTL can answer "public" the first time and
`127.0.0.1` the second. The robust fix checks the address **at connect time**: undici's `Agent`
accepts every `tls.connect()` option in `connect`, including a custom `lookup`. Use undici's own
`fetch` with its own `Agent` (mixing the npm package's classes with Node's global `fetch` can throw),
and record the `undici` dependency in an ADR. Note `lookup` is not called for IP-literal hosts — the
name-only allowlist covers that. Where the platform has one, an **egress proxy** with a deny-list is
the stronger, language-neutral control.

```typescript
import dns from 'node:dns';
import { Agent, fetch } from 'undici';

const egress = new Agent({
  connect: {
    lookup(hostname, options, callback) {
      dns.lookup(hostname, { ...options, all: true }, (err, addresses) => {
        if (err) return callback(err, '', 4);
        if (addresses.length === 0 || addresses.some((a) => isBlocked(a.address))) {
          return callback(new Error(`egress to ${hostname} blocked`), '', 4);   // fail closed
        }
        if (options.all) return callback(null, addresses);
        callback(null, addresses[0].address, addresses[0].family);
      });
    },
  },
});

const resp = await fetch(url, { dispatcher: egress, redirect: 'error', signal: AbortSignal.timeout(5_000) });
```

**CWE:** CWE-918

### Input validation

Validate at the boundary with an explicit schema — zod or class-validator — never trust a raw request body or ad-hoc property access.

```typescript
// Wrong — untyped payload used directly
app.post('/users', (req, res) => {
  const email = req.body.email; // no type, format, or bound checks
});

// Correct — zod validates and narrows at the boundary
const CreateUser = z.object({ email: z.string().email(), age: z.number().int().min(0).max(130) });
const dto = CreateUser.parse(req.body);
```

**CWE:** CWE-20

### Prototype pollution

Never deep-merge untrusted objects into existing ones, and reject keys like `__proto__`, `constructor`, and `prototype`. Prefer `Object.create(null)` maps or a merge that skips prototype keys.

```typescript
// Wrong — attacker keys walk up the prototype chain
function merge(target, src) {
  for (const k in src) target[k] = src[k]; // __proto__ pollutes Object.prototype
}

// Correct — guard dangerous keys (or validate with a schema first)
const FORBIDDEN = new Set(['__proto__', 'constructor', 'prototype']);
function merge(target: Record<string, unknown>, src: Record<string, unknown>) {
  for (const k of Object.keys(src)) {
    if (FORBIDDEN.has(k)) continue;
    target[k] = src[k];
  }
}
```

**CWE:** CWE-1321

### Insecure deserialization / unsafe eval

Never run `eval` or the `Function` constructor on untrusted input, and never deserialize attacker-controlled data into executable code. Parse structured input with `JSON.parse` behind a schema.

```typescript
// Wrong — arbitrary code execution on untrusted input
const result = eval(req.body.expr);
const fn = new Function('return ' + req.body.code);

// Correct — parse as data, then validate
const data = CreateUser.parse(JSON.parse(req.body.payload));
```

**CWE:** CWE-502, CWE-95

### Authentication & token validation

This service is a **resource server**: the IdP signs users in and issues tokens; the service only
validates them — signature against the IdP's published keys (JWKS), plus `iss`, `aud`, expiry and a
pinned algorithm list. Never verify user tokens with a shared secret (whoever holds it can mint any
user), never leave `algorithms` unset, never accept `none`, never `jwt.decode()` and trust the result.
Put the guard in front of **every** route (`APP_GUARD`) and opt out explicitly with `@Public()`.
`jose` v6 is ESM-only — CommonJS projects load it via `require(esm)` (Node 20.19+ / 22.12+). With
Passport, the equivalent is `passport-jwt` with `secretOrKeyProvider: passportJwtSecret({ jwksUri, … })`
from `jwks-rsa`, and the same `issuer` / `audience` / `algorithms`. Roles and scopes are then checked
by a separate authorization guard — a valid token is not permission. The examples for the new
`@nestjs/authentication` package (0.1.x) sign HS256 tokens with the application's own `JWT_SECRET`:
that is the **authorization-server** role (signing users in and issuing tokens), not this service's.
Product services validate the IdP's tokens as below; issuing tokens in-house is an ADR-level
decision, not a recipe.

```typescript
// Wrong — shared secret, algorithm not pinned, or no verification at all
const user = jwt.verify(token, process.env.JWT_SECRET!);    // anyone with the secret mints users
const claims = jwt.decode(token);                           // signature never checked

// Correct — common/guards/jwt-auth.guard.ts: validate the IdP's token, deny by default
import { CanActivate, ExecutionContext, Injectable, Logger, SetMetadata, UnauthorizedException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { Reflector } from '@nestjs/core';
import { createRemoteJWKSet, jwtVerify, type JWTPayload } from 'jose';
import type { Request } from 'express';

export const IS_PUBLIC_KEY = 'isPublic';
export const Public = () => SetMetadata(IS_PUBLIC_KEY, true);   // explicit, reviewable opt-out

@Injectable()
export class JwtAuthGuard implements CanActivate {
  private readonly logger = new Logger(JwtAuthGuard.name);
  private readonly jwks: ReturnType<typeof createRemoteJWKSet>;   // fetched and cached by jose

  constructor(private readonly reflector: Reflector, private readonly config: ConfigService) {
    this.jwks = createRemoteJWKSet(new URL(config.getOrThrow<string>('app.auth.jwksUri')));
  }

  async canActivate(ctx: ExecutionContext): Promise<boolean> {
    if (this.reflector.getAllAndOverride<boolean>(IS_PUBLIC_KEY, [ctx.getHandler(), ctx.getClass()])) {
      return true;
    }
    const req = ctx.switchToHttp().getRequest<Request & { user?: JWTPayload }>();
    const [scheme, token] = req.headers.authorization?.split(' ') ?? [];
    if (scheme !== 'Bearer' || !token) throw new UnauthorizedException();
    try {
      const { payload } = await jwtVerify(token, this.jwks, {
        issuer: this.config.getOrThrow<string>('app.auth.issuer'),
        audience: this.config.getOrThrow<string>('app.auth.audience'),
        algorithms: ['RS256'],                        // exactly what the IdP signs with
      });
      req.user = payload;
      return true;
    } catch (err) {
      this.logger.warn(`token rejected: ${(err as Error).name}`);   // never log the token
      throw new UnauthorizedException();                             // fail closed, no reason echoed
    }
  }
}

// app.module.ts — every route authenticated unless marked @Public()
// `useExisting` (not `useClass`) so tests can replace the guard with overrideProvider(JwtAuthGuard).
providers: [JwtAuthGuard, { provide: APP_GUARD, useExisting: JwtAuthGuard }],
```

**CWE:** CWE-287, CWE-347, CWE-862

### Password storage

Prefer not to store passwords at all — the IdP owns sign-in. If the service must, use **Argon2id**
(`argon2` package) at no less than the OWASP minimum **m = 19 MiB, t = 2, p = 1**; where a native
addon is not possible, Node's built-in **`crypto.scrypt`** with **N = 2^17, r = 8, p = 1** — that needs
128 MiB per hash, above scrypt's default `maxmem` of 32 MiB, so `maxmem` must be raised or the call
throws (and rate-limit the login route — every attempt costs that memory). **bcrypt** (cost ≥ 10) is
for legacy stores only; it silently uses only the first 72 bytes. Re-hash on successful sign-in when
the parameters change. Policy follows **NIST SP 800-63B-4**: minimum **15** characters when the
password is the only factor (**8** with MFA), allow at least **64**, no composition rules, no forced
periodic rotation, and reject passwords on a breached/common-password blocklist.

```typescript
// Wrong — fast, unsalted hash: GPU-crackable in hours
const stored = createHash('sha256').update(password).digest('hex');

// Correct — Argon2id (salt generated and encoded in the result), upgraded on sign-in
import * as argon2 from 'argon2';

const ARGON2 = { type: argon2.argon2id, memoryCost: 19_456, timeCost: 2, parallelism: 1 } as const; // memoryCost in KiB

const stored = await argon2.hash(password, ARGON2);

async function verifyPassword(user: { id: string; passwordHash: string }, password: string): Promise<boolean> {
  if (!(await argon2.verify(user.passwordHash, password))) return false;   // (hash, plaintext)
  if (argon2.needsRehash(user.passwordHash, ARGON2)) {
    await users.updatePasswordHash(user.id, await argon2.hash(password, ARGON2));
  }
  return true;
}

// Fallback without a native addon — node:crypto scrypt (scryptAsync = util.promisify(crypto.scrypt));
// store N, r, p, salt and key together, compare with timingSafeEqual
const key = await scryptAsync(password, salt /* randomBytes(16) */, 64, { N: 2 ** 17, r: 8, p: 1, maxmem: 256 * 1024 * 1024 });
```

**CWE:** CWE-916, CWE-759

### Cryptography & secure randomness

Use `node:crypto` authenticated encryption — **`aes-256-gcm`** with a **random 12-byte IV that is
never reused with the same key**, storing IV + auth tag + ciphertext and calling `setAuthTag()` before
`final()` on decrypt. Keys come from KMS: encrypt data with a per-record or per-tenant data key and
store only the KMS-wrapped data key (envelope encryption). No MD5 / SHA-1 for anything
security-relevant, no ECB, no home-made schemes. Tokens, ids and codes use `crypto.randomBytes` /
`randomUUID` / `randomInt` — never `Math.random()`. Compare secrets (HMACs, API keys) with
`crypto.timingSafeEqual`, which throws on different lengths, so check the length first. Never disable
TLS verification (`rejectUnauthorized: false`, `NODE_TLS_REJECT_UNAUTHORIZED=0`) — trust a private CA
with `ca` / `NODE_EXTRA_CA_CERTS` instead.

```typescript
// Wrong
const resetToken = Math.random().toString(36).slice(2);                // predictable
const cipher = createCipheriv('aes-256-ecb', key, null);              // ECB leaks patterns, no integrity
if (req.headers['x-signature'] === expected) { /* … */ }              // timing leak
const agent = new https.Agent({ rejectUnauthorized: false });         // MITM-able

// Correct
import { createCipheriv, randomBytes, timingSafeEqual } from 'node:crypto';

const resetToken = randomBytes(32).toString('base64url');

const iv = randomBytes(12);                                           // fresh for every message
const cipher = createCipheriv('aes-256-gcm', dataKey, iv);           // dataKey: 32 bytes, unwrapped via KMS
const ciphertext = Buffer.concat([cipher.update(plaintext), cipher.final()]);
const tag = cipher.getAuthTag();                                      // after final(); store iv + tag + ciphertext

const a = Buffer.from(String(req.headers['x-signature'] ?? ''));
const b = Buffer.from(expected);
const valid = a.length === b.length && timingSafeEqual(a, b);
```

**CWE:** CWE-327, CWE-330, CWE-208, CWE-295

### Path traversal & file upload

Never join a caller-supplied name onto a directory and trust it: resolve it and check the result is
still **inside** the base (`base + path.sep`, so `/data/uploads-evil` doesn't pass a `/data/uploads`
check). Store uploads under a **generated** name (never `originalname`), outside any served directory
or in object storage. Bound every upload — multer has **no file-size limit by default** — and check the
type from the **content** (magic number), not the extension or the client's `Content-Type`: NestJS's
`FileTypeValidator` reads the magic number by default; in Express use `file-type`'s
`fileTypeFromBuffer`.

```typescript
// Wrong — ../../etc/passwd; unbounded upload stored under the client's name and type
res.sendFile(path.join(UPLOAD_DIR, req.params.name));
@UseInterceptors(FileInterceptor('file'))

// Correct — contained path
const base = path.resolve(UPLOAD_DIR);
const target = path.resolve(base, req.params.name);
if (!target.startsWith(base + path.sep)) throw new BadRequestException('Invalid file name');

// Correct — bounded, content-checked upload with a generated name
@Post('avatar')
@UseInterceptors(FileInterceptor('file', { limits: { fileSize: 2 * 1024 * 1024, files: 1 } }))
async upload(
  @UploadedFile(new ParseFilePipe({
    validators: [
      new MaxFileSizeValidator({ maxSize: 2 * 1024 * 1024 }),
      new FileTypeValidator({ fileType: /^image\/(png|jpeg)$/ }),   // magic-number check
    ],
  }))
  file: Express.Multer.File,
) {
  await this.storage.put(`avatars/${randomUUID()}`, file.buffer);
}
```

**CWE:** CWE-22, CWE-434

### Mass assignment & excessive data exposure

Bind requests only to DTOs that list the fields the caller may set, and reject the rest: a global
`ValidationPipe({ whitelist: true, forbidNonWhitelisted: true })` strips (`whitelist`) or, with
`forbidNonWhitelisted`, rejects properties without a validation decorator. Use separate create /
update / admin DTOs instead of one DTO with "ignored" fields. Never `repo.save(req.body)` or spread
the body into an entity. On the way out, return a response DTO, not the entity — explicit mapping, or
`plainToInstance(ResponseDto, entity, { excludeExtraneousValues: true })` with `@Expose()` fields, or
`ClassSerializerInterceptor` (it only works on class instances, not plain objects). In Express with
zod, unknown keys are stripped by default; `.strict()` rejects them. (API3:2023 — Broken Object
Property Level Authorization)

```typescript
// Wrong — caller can set role / ownerId / isAdmin; response leaks passwordHash and internals
await this.users.save(req.body);
return await this.users.findOneBy({ id });

// Correct — main.ts
app.useGlobalPipes(new ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true }));

// Correct — a DTO for exactly what this caller may change, and a response DTO
export class UpdateProfileDto {
  @IsString() @MaxLength(100) displayName: string;          // no role, no ownerId
}
await this.users.update({ id: user.id }, { displayName: dto.displayName });
return plainToInstance(UserResponseDto, entity, { excludeExtraneousValues: true });
```

**CWE:** CWE-915, CWE-213

### Rate limiting & resource consumption

Every endpoint has a bound on how often, how big and how long: a global throttler with tighter limits
on sign-in, password reset and other expensive flows (`@nestjs/throttler` — `ttl` is in
**milliseconds**; Express: `express-rate-limit`); a request-body limit; a maximum page size; and a
timeout on every outbound call. Scaled out, the limiter needs a shared store (Redis), and behind a
load balancer `trust proxy` must be set correctly or every client shares one IP. Node runs your
handlers on one thread: CPU-heavy work (hashing, image processing, big JSON/XML, sync crypto or
`*Sync` fs calls) on a request path stalls every request — move it to `worker_threads` or a job queue.
(API4:2023 — Unrestricted Resource Consumption)

```typescript
// Wrong — unbounded list, huge body, no limits, CPU work on the event loop
@Get() findAll() { return this.repo.find(); }
app.use(express.json({ limit: '50mb' }));
const key = pbkdf2Sync(password, salt, 600_000, 32, 'sha256');   // blocks every other request

// Correct — NestJS: global throttler, stricter on sign-in
ThrottlerModule.forRoot({ throttlers: [{ ttl: 60_000, limit: 100 }] }),
providers: [{ provide: APP_GUARD, useClass: ThrottlerGuard }],
@Throttle({ default: { limit: 5, ttl: 60_000 } }) @Post('login')

// Correct — Express: body limit + rate limit
app.use(express.json({ limit: '100kb' }));
app.use('/api', rateLimit({ windowMs: 60_000, limit: 100, standardHeaders: 'draft-8', legacyHeaders: false }));

// Correct — capped pagination, bounded outbound calls (NestJS body limit: app.useBodyParser('json', { limit: '100kb' }))
export class PageQuery { @IsInt() @Min(1) @Max(100) limit = 20; }
const resp = await fetch(url, { signal: AbortSignal.timeout(5_000) });
```

**CWE:** CWE-770, CWE-400

### CORS, CSRF & security headers

Set security headers with `helmet()`. CORS lists the allowed origins explicitly — never reflect any
origin (`origin: true`) or use `*` together with credentials. CSRF matters when the browser sends
credentials automatically (cookie sessions); a pure bearer-token API is not exposed to it. NestJS
≥ 12.1 has built-in protection, `app.enableCsrfProtection()`, which checks `Sec-Fetch-Site` / `Origin`
on every non-`GET`/`HEAD`/`OPTIONS` request (so those must never change state; origins allowed by CORS
are *not* trusted automatically — use its `trustedOrigins`). On Express or older Nest, `csurf` is
deprecated — use `csrf-csrf` (double-submit, needs `cookie-parser`) together with
`SameSite=Strict`/`Lax`, `Secure`, `HttpOnly` cookies. Responses with personal or sensitive data carry
`Cache-Control: no-store`.

```typescript
// Wrong — any site can make credentialed calls; no headers; cookie auth without CSRF protection
app.enableCors({ origin: true, credentials: true });

// Correct — main.ts
import helmet from 'helmet';

app.use(helmet());
app.enableCors({ origin: ['https://app.example.com'], credentials: true });
app.enableCsrfProtection();                              // NestJS ≥ 12.1, cookie-authenticated apps

// Express / NestJS < 12.1 with cookie auth
const { doubleCsrfProtection } = doubleCsrf({ getSecret: () => csrfSecret, getSessionIdentifier: (req) => req.session.id });
app.use(cookieParser(), doubleCsrfProtection);

// Sensitive responses
res.set('Cache-Control', 'no-store');
```

**CWE:** CWE-942, CWE-352, CWE-693

### XML external entities (XXE)

Prefer JSON. If untrusted XML must be parsed, use a parser that does not resolve external entities
and turn entity expansion off. The classic Node hole is `libxmljs` with `noent: true`, which expands
entities, including external ones that read local files. `fast-xml-parser` does not support external
entities; for untrusted input set `processEntities: false` — its internal-entity expansion limits had
several 2026 bypass advisories (e.g. CVE-2026-33036, CVE-2026-33349), so keep it patched (osv-scanner
flags old versions). Bound the request size too.

```typescript
// Wrong — entity expansion on untrusted input: file read, SSRF, billion laughs
const doc = libxmljs.parseXml(req.body, { noent: true });

// Correct — no external entities, no entity expansion
import { XMLParser } from 'fast-xml-parser';
const data = new XMLParser({ processEntities: false }).parse(req.body);
```

**CWE:** CWE-611, CWE-776

### Security logging & error handling

Log with the structured logger (pino) and redact credentials by path — `Authorization`, cookies,
passwords, tokens; redact paths are case-sensitive and must never come from user input. Put caller
data in **fields**, not interpolated into the message (log injection / forged entries). Log security
events — sign-in failure, authorization denial, rate-limit hit, validation reject — with the
correlation id. One global exception filter returns the shared error envelope (RFC 9457 Problem
Details + `error_code` + `correlation_id`, `patterns/operational-excellence.md`) and never a stack
trace, SQL error or internal message. Checks fail closed: a `catch` around an authorization or
validation decision denies. Do not keep serving after an uncaught exception — the process is in an
unknown state; log it and exit so the orchestrator restarts it (Node already crashes on an unhandled
rejection by default — don't add a handler that swallows it). (A09:2025 Security Logging & Alerting
Failures, A10:2025 Mishandling of Exceptional Conditions)

```typescript
// Wrong — token in the log, user data in the message, internals to the client, zombie process
logger.info(`login ${req.body.email} auth=${req.headers.authorization}`);
res.status(500).json({ message: err.message, stack: err.stack });
process.on('uncaughtException', (err) => logger.error(err));

// Correct — redaction, fields not interpolation
export const logger = pino({
  redact: {
    paths: ['req.headers.authorization', 'req.headers.cookie', 'body.password', 'body.token'],
    censor: '[REDACTED]',
  },
});
logger.warn({ event: 'auth.login_failed', userId, correlationId }, 'login failed');

// Correct — global filter emits the shared envelope, details only in the log
response.status(status).type('application/problem+json').json({
  type: 'about:blank',
  title: status >= 500 ? 'Internal Server Error' : title,
  status,
  error_code: status >= 500 ? 'INTERNAL_ERROR' : errorCode,
  instance: request.url,
  correlation_id: correlationId,
});

// Correct — unknown state: log and exit, let the platform restart
process.on('uncaughtException', (err) => {
  logger.fatal({ err }, 'uncaught exception');
  process.exit(1);
});
```

**CWE:** CWE-532, CWE-117, CWE-209, CWE-636

### Regular-expression DoS (ReDoS)

V8's regex engine backtracks: a pattern with nested or overlapping quantifiers (`(a+)+`, `(\w|\d)*`)
can take exponential time on a crafted input and, on Node's single thread, freeze the whole service.
Avoid such patterns on untrusted input, bound the input length **before** matching, prefer the
validators of class-validator / zod for formats, and never compile a caller-supplied pattern with
`RegExp` — use the `re2` package (linear time; no backreferences or lookahead) when users can
supply patterns.

```typescript
// Wrong — nested quantifier on untrusted input; user-supplied pattern on the backtracking engine
const NAME = /^([a-zA-Z]+\s?)*$/;
const re = new RegExp(req.query.pattern as string);

// Correct — bounded input, linear pattern, RE2 for user patterns
if (name.length > 100) throw new BadRequestException();
const NAME = /^[a-zA-Z]+(?: [a-zA-Z]+)*$/;
import RE2 from 're2';
const re = new RE2(String(req.query.pattern));
```

**CWE:** CWE-1333

### Supply chain & dependencies

Commit the lockfile and install with **`npm ci`** in CI (exact lockfile versions; fails if
`package.json` and the lockfile disagree) — never `npm install`. Pin versions (`save-exact=true` in
`.npmrc`). Install scripts run arbitrary code: use `npm ci --ignore-scripts` where the project
allows it (it breaks packages with native builds such as `argon2` or `re2` — rebuild those
explicitly). Run `npm audit signatures` to verify registry signatures and provenance attestations of
what was installed. Before adding a package check its name (typosquats: `expres`, `lodahs`),
maintainer activity and download history; a new top-level dependency needs an ADR (`AGENTS.md`).
osv-scanner in G3-Static reads the lockfile for known CVEs and licences — it does not catch a
malicious package with no advisory yet. (A03:2025 Software Supply Chain Failures)

```yaml
# Wrong — resolves new versions at build time, runs every install script
- run: npm install

# Correct — exact lockfile, scripts off where possible, signatures verified
- run: npm ci --ignore-scripts
- run: npm rebuild argon2          # only the native modules the project actually needs
- run: npm audit signatures
```

**CWE:** CWE-1104, CWE-1357, CWE-506

---

## 3. Common Pitfalls

| Pitfall | Why It Hurts | Do This Instead |
|---------|-------------|-----------------|
| Not using `ValidationPipe` globally | Raw unvalidated input reaches services | Set in `main.ts` with `whitelist: true` |
| Circular module dependencies | App fails to bootstrap, unclear errors | Use `forwardRef()` or restructure modules |
| Synchronous operations in handlers | Blocks the event loop, degrades throughput | Always `await` I/O, use worker threads for CPU |
| Leaking entity internals in responses | Exposes DB schema, breaks API contract | Use `class-transformer` with `@Expose()` |
| Missing `@Injectable()` on providers | Cryptic DI resolution errors at runtime | Always decorate injectable classes |
| Not closing DB connections in tests | Connection pool exhaustion, flaky CI | Use `afterAll` to destroy data source |
| Catching errors in controller instead of filter | Inconsistent error format, repeated code | Let exceptions propagate to global filter |
| Using `any` types for request/response | Loses type safety, bugs slip through | Define DTOs and use generics |

---

## 4. Integration with the SDLC Framework

### Specs → Code
- Spec endpoint table → NestJS controller methods with matching decorators
- Spec DTO definitions → `class-validator` decorated DTOs
- Spec business rules → service methods with matching validation logic

### OpenAPI Alignment
- The contract is `docs/api/openapi.yaml` (design-first; `AGENTS.md` — every public API change updates
  it in the same PR).
- Generate the document the code serves — NestJS: `@nestjs/swagger` with
  `SwaggerModule.createDocument()`; Express: `swagger-jsdoc` with JSDoc annotations.
- CI compares what the code serves with the contract: `oasdiff breaking` **fails** on anything that
  breaks it (a removed endpoint or field, a changed type, a new required parameter);
  `oasdiff changelog` lists every other difference for the reviewer. A plain text `diff` is not a
  check — key order and JSON-vs-YAML make it differ on identical contracts.

### Test ↔ test_preview Mapping
- Spec happy-path scenario → E2E test with `supertest`
- Spec edge cases → unit tests for service methods
- Spec error codes → assertions on the error envelope's `error_code` (and `application/problem+json`)

### ADR Compliance
- Migration filenames include ADR references
- ORM choice (TypeORM vs Prisma) documented in ADR and enforced by linter config

### CI Integration
The shared gates do this already — the project adds nothing for it:
- **G1** (`unit_tests_js`) runs the unit tests with coverage (Jest or Vitest, detected from
  `package.json`) and gates coverage on changed lines; `nodeWorkingDirectory` points at the service.
- **G2** (`lint_types_js`) runs ESLint (the project's config, plus `no-console`) and `tsc --noEmit`.
- **G3-Static** runs Opengrep (SAST) and osv-scanner (dependencies, licences).

Project-side, keep these in the build:

```yaml
# Relevant project build steps
- run: npm run test:e2e                                   # supertest against the spec's endpoints
- run: npx ts-node src/generate-openapi.ts > openapi.json
- run: oasdiff breaking docs/api/openapi.yaml openapi.json --fail-on ERR   # oasdiff is a Go binary, not an npm package
- run: npx prisma migrate deploy                          # or typeorm migration:run — deploy step, not CI
```
