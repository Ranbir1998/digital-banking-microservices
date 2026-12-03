# TypeScript Frontend Guidelines (Angular / React)

> **When does Cody load this?** Whenever an approved spec targets a web frontend. The Angular section
> targets **Angular 21+** (22 current; 17–19 are end-of-life, 20 ends 2026-11-28) — standalone
> components, signals, zoneless change detection, Vitest. The React section targets React 18+ with
> modern patterns. On an older Angular codebase, follow the project's version (`agent.md §12.2`) and
> upgrade with `ng update` one major at a time.

---

## 1. Canonical Folder Structures

### Angular

File names follow the current Angular style guide: hyphenated, named after what the file holds,
**no `.component` / `.service` type suffix** (`order-list.ts`, not `order-list.component.ts`) — what
`ng generate` produces since v20. An existing project keeps its own convention.

```
public/                             # static files served as-is (replaces src/assets since v18)
├── config.json                     # runtime config, written per environment at deploy time
└── i18n/
    ├── en.json
    └── it.json
src/
├── main.ts                         # bootstrapApplication(App, appConfig)
├── styles/
│   ├── tokens.css                  # GENERATED from Figma tokens (Shared Patterns)
│   └── global.css
└── app/
    ├── app.ts                      # root component
    ├── app.html
    ├── app.config.ts               # providers: router, HttpClient, interceptors, runtime config
    ├── app.routes.ts               # top-level routes, features lazy-loaded
    ├── core/
    │   ├── api/                    # GENERATED client from docs/api/openapi.yaml (§4)
    │   ├── config/
    │   │   └── app-config.ts       # loads public/config.json before the app starts
    │   ├── interceptors/
    │   │   ├── auth-interceptor.ts # BFF session: 401 → login via the BFF; attaches no token
    │   │   └── error-interceptor.ts
    │   └── guards/
    │       └── auth-guard.ts
    ├── shared/
    │   ├── ui/                     # design-system components (Storybook stories beside them)
    │   │   ├── loading-spinner/
    │   │   └── error-banner/
    │   ├── notifications.ts
    │   └── pipes/
    └── features/
        └── orders/
            ├── orders.routes.ts
            ├── order-list/
            │   ├── order-list.ts
            │   ├── order-list.html
            │   └── order-list.spec.ts
            ├── order-list-item/
            ├── order-form/
            ├── order-api.ts        # HTTP access for the feature
            ├── order-store.ts      # SignalStore (only when state is shared)
            └── order.model.ts
```

No `environments/*.ts` for URLs or flags: a value compiled into the bundle forces one build per
environment. Build once, and load `config.json` at startup (Recipe: App Config) — the same artefact
then moves dev → staging → prod.

### React

```
src/
├── app/
│   ├── App.tsx
│   ├── router.tsx                  # React Router v6 config
│   └── providers.tsx               # QueryClient, theme, i18n
├── components/
│   ├── ui/                         # Shared design-system components
│   │   ├── Button/
│   │   │   ├── Button.tsx
│   │   │   ├── Button.test.tsx
│   │   │   └── index.ts
│   │   └── ErrorBoundary/
│   ├── layout/
│   │   ├── Header.tsx
│   │   └── Sidebar.tsx
│   └── forms/
│       └── FormField.tsx
├── features/
│   └── orders/
│       ├── api/
│       │   └── orders.api.ts       # TanStack Query hooks
│       ├── components/
│       │   ├── OrderList.tsx
│       │   └── OrderDetail.tsx
│       ├── hooks/
│       │   └── useOrderFilters.ts
│       ├── types/
│       │   └── order.types.ts
│       └── index.ts                # Public barrel
├── hooks/
│   ├── useDebounce.ts
│   └── useMediaQuery.ts
├── lib/
│   ├── api-client.ts               # Axios/fetch wrapper
│   └── query-client.ts
├── stores/
│   └── ui.store.ts                 # Zustand for client state
├── styles/
│   ├── tokens.css                  # CSS variables from Figma
│   └── global.css
├── i18n/
│   ├── config.ts
│   └── locales/
│       ├── en.json
│       └── it.json
└── test/
    ├── setup.ts                    # Vitest global setup
    └── mocks/
        └── handlers.ts             # MSW handlers
```

---

## 2. Recipes

---

## Angular Recipes

Applies to every recipe below:

- **Standalone by default** (v19+): do not write `standalone: true`, and no `NgModule`s in new code.
- **Zoneless** (default for new apps since v21) and **OnPush** (default change detection since v22):
  the view updates when a signal it reads changes, an input changes, or an event fires — not after
  every `setTimeout`. Keep component state in signals. On v21, set
  `changeDetection: ChangeDetectionStrategy.OnPush` explicitly.
- **`inject()`** over constructor parameters; `input()` / `output()` / `model()` over `@Input` /
  `@Output`; members read by the template are `protected`, Angular-initialised ones `readonly`.

### Recipe: App Config (providers + runtime configuration)

```typescript
// core/config/app-config.ts
import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

export interface RuntimeConfig {
  apiUrl: string;          // the BFF / API origin — the browser holds no OAuth client config or tokens
}

@Injectable({ providedIn: 'root' })
export class AppConfig {
  private readonly http = inject(HttpClient);
  private readonly config = signal<RuntimeConfig | null>(null);

  async load(): Promise<void> {
    this.config.set(await firstValueFrom(this.http.get<RuntimeConfig>('/config.json')));
  }

  get apiUrl(): string {
    const c = this.config();
    if (!c) throw new Error('AppConfig read before load()');   // fail loudly, never a silent default
    return c.apiUrl;
  }
}
```

```typescript
// app.config.ts
import { ApplicationConfig, inject, provideAppInitializer,
         provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { routes } from './app.routes';
import { AppConfig } from './core/config/app-config';
import { authInterceptor } from './core/interceptors/auth-interceptor';
import { errorInterceptor } from './core/interceptors/error-interceptor';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes, withComponentInputBinding()),   // route params arrive as input()s
    provideHttpClient(withInterceptors([authInterceptor, errorInterceptor])),
    provideAppInitializer(() => inject(AppConfig).load()),
  ],
};
```

`HttpClient` uses the Fetch API by default since v22 (`withFetch()` is deprecated; `withXhr()` keeps
the old backend, e.g. for upload-progress events).

### Recipe: New Feature Component

```typescript
// features/orders/order-list/order-list.ts
import { Component, inject } from '@angular/core';
import { OrderStore } from '../order-store';
import { OrderListItem } from '../order-list-item/order-list-item';
import { LoadingSpinner } from '../../../shared/ui/loading-spinner/loading-spinner';

@Component({
  selector: 'app-order-list',
  imports: [OrderListItem, LoadingSpinner],
  template: `
    @if (store.isLoading()) {
      <app-loading-spinner />
    } @else if (store.error()) {
      <div role="alert" class="error-banner">{{ store.error() }}</div>
    } @else {
      <ul class="order-list" role="list">
        @for (order of store.orders(); track order.id) {
          <app-order-list-item [order]="order" (selected)="store.selectOrder($event)" />
        } @empty {
          <li class="empty-state">No orders found.</li>
        }
      </ul>
    }
  `,
})
export class OrderList {
  protected readonly store = inject(OrderStore);

  constructor() {
    this.store.loadOrders();
  }
}
```

```typescript
// features/orders/order-list-item/order-list-item.ts
import { Component, input, output } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { Order } from '../order.model';

@Component({
  selector: 'app-order-list-item',
  imports: [CurrencyPipe],
  template: `
    <li>
      <button type="button" (click)="selected.emit(order().id)">
        {{ order().id }} — {{ order().total | currency }}
      </button>
    </li>
  `,
})
export class OrderListItem {
  readonly order = input.required<Order>();
  readonly selected = output<string>();
}
```

### Recipe: Data Access (HttpClient + `httpResource`)

**Reads** that follow component state are `httpResource()` (stable since v22): it re-fetches when
the signals it reads change, and exposes `value()`, `isLoading()`, `error()` and `reload()` as signals.
**Writes** stay `HttpClient` calls returning an `Observable`. Use the types generated from the
OpenAPI contract (§4) rather than hand-written ones.

```typescript
// features/orders/order-api.ts
import { HttpClient, httpResource } from '@angular/common/http';
import { Injectable, Signal, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { AppConfig } from '../../core/config/app-config';
import { CreateOrderRequest, Order } from './order.model';

@Injectable({ providedIn: 'root' })   // v22 also offers @Service() for root singletons
export class OrderApi {
  private readonly http = inject(HttpClient);
  private readonly config = inject(AppConfig);
  private get baseUrl() { return `${this.config.apiUrl}/api/v1/orders`; }

  /** Call from an injection context (a component field initialiser). */
  ordersByStatus(status: Signal<string | undefined>) {
    return httpResource<Order[]>(() => ({
      url: this.baseUrl,
      params: status() ? { status: status()! } : {},
    }));
  }

  getAll(): Observable<Order[]> {
    return this.http.get<Order[]>(this.baseUrl);
  }

  create(request: CreateOrderRequest): Observable<Order> {
    return this.http.post<Order>(this.baseUrl, request);
  }
}
```

```typescript
// a component that filters with a route query param (withComponentInputBinding)
export class OrdersPage {
  readonly status = input<string>();                     // ?status=shipped
  protected readonly orders = inject(OrderApi).ordersByStatus(this.status);
  // template: @if (orders.hasValue()) { @for (o of orders.value(); track o.id) { … } }
}
```

### Recipe: State Management (NgRx SignalStore)

Reach for a store only when several components share state; component-local state is a `signal()`,
derived state `computed()` (or `linkedSignal()` when it must also be writable). Never use `effect()`
to copy one signal into another.

```typescript
// features/orders/order-store.ts
import { computed, inject } from '@angular/core';
import { patchState, signalStore, withComputed, withMethods, withState } from '@ngrx/signals';
import { rxMethod } from '@ngrx/signals/rxjs-interop';
import { tapResponse } from '@ngrx/operators';
import { pipe, switchMap, tap } from 'rxjs';
import { OrderApi } from './order-api';
import { Order } from './order.model';

interface OrderState {
  orders: Order[];
  isLoading: boolean;
  error: string | null;
  selectedId: string | null;
}

const initialState: OrderState = { orders: [], isLoading: false, error: null, selectedId: null };

export const OrderStore = signalStore(
  { providedIn: 'root' },
  withState(initialState),
  withComputed((state) => ({
    selectedOrder: computed(() => state.orders().find((o) => o.id === state.selectedId())),
  })),
  withMethods((store, orderApi = inject(OrderApi)) => ({
    loadOrders: rxMethod<void>(
      pipe(
        tap(() => patchState(store, { isLoading: true, error: null })),
        switchMap(() =>
          orderApi.getAll().pipe(
            tapResponse({
              next: (orders) => patchState(store, { orders, isLoading: false }),
              error: () => patchState(store, { error: 'Orders could not be loaded.', isLoading: false }),
            })
          )
        )
      )
    ),
    selectOrder(id: string) {
      patchState(store, { selectedId: id });
    },
  }))
);
```

Show users a message you wrote, not `err.message`: a raw HTTP error text leaks internals and is not
translatable.

### Recipe: Forms (Signal Forms)

Signal Forms are stable since v22: the model is a signal, the schema declares the validation rules in
one place, and `[formField]` binds an input to a field. Reactive Forms remain supported — a project
already on them keeps them; do not mix both in one form.

```typescript
// features/orders/order-form/order-form.ts
import { Component, output, signal } from '@angular/core';
import { email, form, FormField, required } from '@angular/forms/signals';

export interface OrderFormModel {
  customerEmail: string;
  reference: string;
}

@Component({
  selector: 'app-order-form',
  imports: [FormField],
  template: `
    <form (submit)="onSubmit($event)" novalidate>
      <label for="email">Customer e-mail</label>
      <input id="email" type="email" [formField]="orderForm.customerEmail"
             [attr.aria-invalid]="orderForm.customerEmail().invalid()" aria-describedby="email-errors" />
      @if (orderForm.customerEmail().touched() && orderForm.customerEmail().invalid()) {
        <ul id="email-errors" class="field-errors">
          @for (error of orderForm.customerEmail().errors(); track error) {
            <li>{{ error.message }}</li>
          }
        </ul>
      }

      <label for="reference">Reference</label>
      <input id="reference" [formField]="orderForm.reference" />

      <button type="submit">Create order</button>
    </form>
  `,
})
export class OrderForm {
  readonly submitted = output<OrderFormModel>();      // the page maps it to the API request

  protected readonly model = signal<OrderFormModel>({ customerEmail: '', reference: '' });
  protected readonly orderForm = form(this.model, (path) => {
    // Mirror the spec's field rules — and the backend's Bean Validation — one rule per line.
    required(path.customerEmail, { message: 'E-mail is required' });
    email(path.customerEmail, { message: 'Enter a valid e-mail address' });
    required(path.reference, { message: 'Reference is required' });
  });

  protected onSubmit(event: Event) {
    event.preventDefault();
    if (!this.orderForm().valid()) return;
    this.submitted.emit(this.model());
  }
}
```

Client-side validation is for the user; the server validates again (`java.md` → Bean Validation) and
its 422 `errors[]` are shown against the same fields.

### Recipe: Error Handling (HTTP Interceptor)

```typescript
// core/interceptors/error-interceptor.ts
import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { Notifications } from '../../shared/notifications';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const router = inject(Router);
  const notifications = inject(Notifications);

  return next(req).pipe(
    catchError((error: HttpErrorResponse) => {
      // The backend answers with the shared error envelope (RFC 9457 + error_code + correlation_id).
      const correlationId = error.error?.correlation_id;
      switch (error.status) {
        case 401:
          router.navigate(['/login']);
          break;
        case 403:
          notifications.error('You do not have permission for this action.');
          break;
        case 404:
        case 422:
          break; // handled by the component / form that made the call
        default:
          notifications.error('An unexpected error occurred. Please try again.', correlationId);
      }
      return throwError(() => error);
    })
  );
};
```

Showing the `correlation_id` lets support find the request in the backend logs.

### Recipe: Angular Testing (Vitest)

`ng test` runs **Vitest** by default since v21 (Karma projects migrate with the `migrate-karma-to-vitest`
schematic; an established Jest suite may stay — the `sdlc-write-tests` skill, existing-framework preservation).
Tests run zoneless, like the app: after changing state, `await fixture.whenStable()` instead of
relying on zone.js.

```typescript
// features/orders/order-list/order-list.spec.ts
import { TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { OrderList } from './order-list';
import { OrderStore } from '../order-store';

describe('OrderList', () => {
  const mockStore = {
    orders: signal([{ id: '1', status: 'pending', total: 99.99, createdAt: new Date().toISOString() }]),
    isLoading: signal(false),
    error: signal<string | null>(null),
    loadOrders: vi.fn(),
    selectOrder: vi.fn(),
  };

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [OrderList],
      providers: [{ provide: OrderStore, useValue: mockStore }],   // no HTTP: the store is the seam
    });
  });

  it('US-1234.AC-1 renders one item per order', async () => {
    const fixture = TestBed.createComponent(OrderList);
    await fixture.whenStable();
    expect(fixture.nativeElement.querySelectorAll('app-order-list-item').length).toBe(1);
  });

  it('US-1234.EC-1 shows the empty state when there are no orders', async () => {
    mockStore.orders.set([]);
    const fixture = TestBed.createComponent(OrderList);
    await fixture.whenStable();
    expect(fixture.nativeElement.querySelector('.empty-state').textContent).toContain('No orders found');
  });
});
```

Set a signal input from a test with `fixture.componentRef.setInput('order', order)`. To test a service
that calls the backend, provide `provideHttpClient()` **and** `provideHttpClientTesting()` — the
testing provider only replaces the backend of a client that already exists — and assert with
`HttpTestingController`.

G1 runs `ng test --watch=false --coverage --coverage-reporters=cobertura` for an Angular workspace
and gates the changed lines (no project change needed).

---

## React Recipes

### Recipe: New Feature Component

```tsx
// features/orders/components/OrderList.tsx
import { useOrders } from '../api/orders.api';
import { useOrderFilters } from '../hooks/useOrderFilters';
import { ErrorBoundary } from '@/components/ui/ErrorBoundary';
import { Skeleton } from '@/components/ui/Skeleton';

export function OrderList() {
  const { filters, setFilter } = useOrderFilters();
  const { data: orders, isLoading, error } = useOrders(filters);

  if (isLoading) return <Skeleton count={5} height={72} />;
  if (error) return <ErrorAlert error={error} />;

  return (
    <section aria-label="Orders">
      <ul role="list" className="space-y-3">
        {orders?.length === 0 ? (
          <li className="text-center text-muted py-8">No orders found.</li>
        ) : (
          orders?.map((order) => (
            <OrderListItem key={order.id} order={order} />
          ))
        )}
      </ul>
    </section>
  );
}
```

### Recipe: API Layer (TanStack Query)

```typescript
// features/orders/api/orders.api.ts
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import type { Order, CreateOrderRequest, OrderFilters } from '../types/order.types';

const orderKeys = {
  all: ['orders'] as const,
  list: (filters: OrderFilters) => [...orderKeys.all, 'list', filters] as const,
  detail: (id: string) => [...orderKeys.all, 'detail', id] as const,
};

export function useOrders(filters: OrderFilters = {}) {
  return useQuery({
    queryKey: orderKeys.list(filters),
    queryFn: () => apiClient.get<Order[]>('/api/v1/orders', { params: filters }),
  });
}

export function useOrder(id: string) {
  return useQuery({
    queryKey: orderKeys.detail(id),
    queryFn: () => apiClient.get<Order>(`/api/v1/orders/${id}`),
    enabled: !!id,
  });
}

export function useCreateOrder() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateOrderRequest) =>
      apiClient.post<Order>('/api/v1/orders', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: orderKeys.all });
    },
  });
}
```

### Recipe: Client State (Zustand)

```typescript
// stores/ui.store.ts
import { create } from 'zustand';
import { devtools } from 'zustand/middleware';

interface UIState {
  sidebarOpen: boolean;
  theme: 'light' | 'dark' | 'system';
  toggleSidebar: () => void;
  setTheme: (theme: UIState['theme']) => void;
}

export const useUIStore = create<UIState>()(
  devtools((set) => ({
    sidebarOpen: true,
    theme: 'system',
    toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
    setTheme: (theme) => set({ theme }),
  }))
);
```

### Recipe: Error Boundaries

```tsx
// components/ui/ErrorBoundary/ErrorBoundary.tsx
import { Component, type ErrorInfo, type ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
  onError?: (error: Error, errorInfo: ErrorInfo) => void;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    this.props.onError?.(error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback ?? (
        <div role="alert" className="p-4 border border-destructive rounded-md">
          <h2 className="text-lg font-semibold">Something went wrong</h2>
          <p className="text-muted-foreground">{this.state.error?.message}</p>
          <button onClick={() => this.setState({ hasError: false, error: null })}>
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
```

### Recipe: React Testing

```tsx
// features/orders/components/OrderList.test.tsx
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { OrderList } from './OrderList';

const server = setupServer(
  http.get('/api/v1/orders', () =>
    HttpResponse.json([
      { id: '1', status: 'pending', total: 99.99, createdAt: '2024-01-15T10:00:00Z' },
      { id: '2', status: 'shipped', total: 149.50, createdAt: '2024-01-14T09:00:00Z' },
    ])
  )
);

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
  );
}

describe('OrderList', () => {
  it('renders orders after loading', async () => {
    renderWithProviders(<OrderList />);
    await waitFor(() => {
      expect(screen.getAllByRole('listitem')).toHaveLength(2);
    });
  });

  it('shows empty state when no orders', async () => {
    server.use(http.get('/api/v1/orders', () => HttpResponse.json([])));
    renderWithProviders(<OrderList />);
    await waitFor(() => {
      expect(screen.getByText(/no orders found/i)).toBeInTheDocument();
    });
  });

  it('shows error state on API failure', async () => {
    server.use(http.get('/api/v1/orders', () => HttpResponse.error()));
    renderWithProviders(<OrderList />);
    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
  });
});
```

---

## Shared Patterns

### Recipe: Design-Token Pipeline (Figma → Style Dictionary → CSS variables)

The code counterpart to the `sdlc-design-ux` skill's **Flow R5** (Design→Code handoff). One
token source, transformed once, consumed identically by Angular and React — no framework
or vendor component library required. **Style Dictionary** (open-source) is the build step
that turns the platform-neutral token export into CSS custom properties.

**Step 1 — Figma export → platform-neutral tokens JSON.** Faye exports Figma variables
(colors, spacing, radii) plus a `dark` theme set; Cody commits them as the token source.

```json
// tokens/tokens.json — exported from Figma variables (source of truth, not hand-copied)
{
  "color": {
    "primary":  { "value": "#2563eb" },
    "surface":  { "value": "#ffffff", "darkValue": "#0f172a" },
    "text":     { "value": "#0f172a", "darkValue": "#f8fafc" },
    "border":   { "value": "#e2e8f0", "darkValue": "#334155" }
  },
  "spacing": { "sm": { "value": "0.5rem" }, "md": { "value": "1rem" } },
  "radius":  { "md": { "value": "0.5rem" } }
}
```

**Step 2 — Style Dictionary config.** Emit `:root` from `value` and a themed override from
`darkValue`, so a single source produces both token sets.

```javascript
// style-dictionary.config.js
export default {
  source: ['tokens/tokens.json'],
  platforms: {
    css: {
      transformGroup: 'css',
      buildPath: 'src/styles/',
      files: [
        {
          destination: 'tokens.css',
          format: 'css/variables',
          options: { outputReferences: true },
        },
        {
          // Dark theme: re-map tokens that declare a darkValue
          destination: 'tokens.dark.css',
          format: 'css/variables',
          filter: (token) => token.original.darkValue !== undefined,
          options: { selector: '[data-theme="dark"]' },
        },
      ],
    },
  },
};
```

Run in CI (`npx style-dictionary build`) and fail on an uncommitted diff — the same
"generated artifacts stay in sync" rule used for OpenAPI types in §4.

**Step 3 — generated CSS custom properties.** Consumed via `var(--color-*)`; the
`[data-theme="dark"]` block is toggled by the theme store (see React `useUIStore` above).

```css
/* src/styles/tokens.css — GENERATED, do not edit by hand */
:root {
  --color-primary: #2563eb;
  --color-surface: #ffffff;
  --color-text: #0f172a;
  --color-border: #e2e8f0;
  --spacing-sm: 0.5rem;
  --spacing-md: 1rem;
  --radius-md: 0.5rem;
}

/* src/styles/tokens.dark.css — GENERATED */
[data-theme="dark"] {
  --color-surface: #0f172a;
  --color-text: #f8fafc;
  --color-border: #334155;
}
```

### Accessibility Patterns

**Angular** — use the CDK's a11y primitives rather than hand-rolled ones: `LiveAnnouncer` for status
messages, `cdkTrapFocus` for dialogs, `FocusKeyManager` / `ActiveDescendantKeyManager` for keyboard
navigation in lists and menus. Angular Aria (`@angular/aria`, stable since v22) adds headless,
accessible patterns (tabs, listbox, menu…) to build on.

```typescript
// Announce the result of an action to screen readers (Angular CDK)
import { inject } from '@angular/core';
import { LiveAnnouncer } from '@angular/cdk/a11y';

export class OrderForm {
  private readonly announcer = inject(LiveAnnouncer);
  // after a successful create:
  //   this.announcer.announce('Order created', 'polite');
}
```

**React** — keyboard navigation hook:

```tsx
// Keyboard navigation hook (React)
export function useRovingFocus(itemCount: number) {
  const [focusIndex, setFocusIndex] = useState(0);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setFocusIndex((i) => (i + 1) % itemCount);
        break;
      case 'ArrowUp':
        e.preventDefault();
        setFocusIndex((i) => (i - 1 + itemCount) % itemCount);
        break;
      case 'Home':
        e.preventDefault();
        setFocusIndex(0);
        break;
      case 'End':
        e.preventDefault();
        setFocusIndex(itemCount - 1);
        break;
    }
  };

  return { focusIndex, handleKeyDown };
}
```

### i18n Setup

**Angular** — two supported routes; record the choice in an ADR:

- **`@angular/localize`** (built in): `i18n` attributes in templates, `ng extract-i18n`, one build per
  locale. Smallest runtime, but switching language means loading another build.
- **Transloco** (runtime, JSON files in `public/i18n/`, as in the folder tree): one build, language
  switch at runtime.

```typescript
// app.config.ts (Transloco) — add to providers
import { isDevMode } from '@angular/core';
import { provideTransloco } from '@jsverse/transloco';
import { TranslocoHttpLoader } from './core/i18n/transloco-loader';

provideTransloco({
  config: { availableLangs: ['en', 'it', 'de', 'fr'], defaultLang: 'en',
            reRenderOnLangChange: true, prodMode: !isDevMode() },
  loader: TranslocoHttpLoader,                        // GETs /i18n/<lang>.json
});
// template: {{ 'orders.title' | transloco }}  (import TranslocoPipe in the component)
```

**React** — react-i18next:

```typescript
// i18n/config.ts (React — react-i18next)
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import HttpBackend from 'i18next-http-backend';
import LanguageDetector from 'i18next-browser-languagedetector';

i18n
  .use(HttpBackend)
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    fallbackLng: 'en',
    supportedLngs: ['en', 'it', 'de', 'fr'],
    interpolation: { escapeValue: false },
    backend: { loadPath: '/locales/{{lng}}/{{ns}}.json' },
  });

export default i18n;
```

### Recipe: Vitest (config + example test)

**Vitest** is the default test runner for new React (Vite) projects and, since v21, for Angular
(`ng test` — see the Angular testing recipe; Angular configures it through `angular.json`, so the
`vitest.config.ts` below is for React). It is *not* a migration mandate: match the project's
established runner, per the `sdlc-write-tests` skill "Existing-test-framework preservation" — a working Jest
or Karma suite stays until the team decides to move.

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,               // describe/it/expect without imports
    environment: 'jsdom',        // DOM for component tests
    setupFiles: ['./src/test/setup.ts'],  // e.g. @testing-library/jest-dom matchers
    coverage: {
      provider: 'v8',
      reporter: ['text', 'lcov'],
      thresholds: { lines: 80, functions: 80, branches: 75 },
    },
  },
});
```

```tsx
// features/orders/hooks/useOrderFilters.test.ts
import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useOrderFilters } from './useOrderFilters';

describe('useOrderFilters', () => {
  it('updates a single filter without dropping the others', () => {
    const { result } = renderHook(() => useOrderFilters());
    act(() => result.current.setFilter('status', 'shipped'));
    expect(result.current.filters).toEqual({ status: 'shipped' });
  });
});
```

`vitest run --coverage` emits the same `lcov` report the CI `--coverage` step (§4) expects, so
Vitest slots into the existing G1 coverage gate with no pipeline change — swap `npm run test`
to call `vitest run` and keep the reporter format.

### Recipe: Component Library with Storybook

Organize shared UI (the `components/ui/` or `shared/components/` trees above) as a component
library documented with **Storybook** (open-source). One story file per component, rendered in
isolation from app state — this is the workshop for the design-token pipeline output, so
components are reviewed against the same `var(--color-*)` values designers approved. Do not name
or assume any specific vendor component library; these primitives are the project's own.

- **Story-per-component:** a `Component.stories.tsx` beside each component, one named export per
  meaningful state (default, loading, error, disabled, empty).
- **Accessibility addon:** enable `@storybook/addon-a11y` so every story runs axe-core checks in
  the panel — catching the WCAG 2.2 AA gaps flagged in Common Pitfalls at authoring time, not in CI.
- **Visual review:** Storybook is the surface for design/PR visual sign-off; wire snapshot or
  visual-regression checks against it in CI if the project needs pixel stability.

For Angular the story file is `button.stories.ts` and the types come from `@storybook/angular`
(`Meta<Button>`, `StoryObj<Button>`); the stories and the a11y addon work the same way.

```tsx
// components/ui/Button/Button.stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { Button } from './Button';

const meta: Meta<typeof Button> = {
  title: 'UI/Button',
  component: Button,
  parameters: { a11y: { test: 'error' } },  // fail the story on axe violations
  args: { children: 'Save order' },
};
export default meta;

type Story = StoryObj<typeof Button>;

export const Primary: Story = { args: { variant: 'primary' } };
export const Loading: Story = { args: { loading: true } };
export const Disabled: Story = { args: { disabled: true } };
```

---

## Security-sensitive patterns

Write these client-side idioms correctly the first time — their insecure forms are among the most common (and most damaging) defects in Angular/React front-ends. These are the *write-it-right-the-first-time* counterpart to the review-time checks in the `sdlc-review-security` skill (OWASP/CWE) — same CWE vocabulary, no duplication: this section says how to write it, that skill says how to find it when it wasn't.

### Secure coding approach

**Baseline.** Build every frontend to **OWASP ASVS 5.0 Level 2** by default, or **Level 3** when
`agent.md §12` records it for the project. In ASVS 5.0 the browser-side requirements have their own
chapter, **V3 Web Frontend Security**: cookie setup, security headers (CSP, HSTS, `Referrer-Policy`,
`frame-ancestors`), origin separation and `postMessage`, and Subresource Integrity. V1 Encoding and
Sanitization, V8 Authorization, V10 OAuth and OIDC, V11 Cryptography and V14 Data Protection also
apply. The Story spec's `security` block (`auth`, `data_classification`, `pii`, `threat_notes`) says
what this change must protect; risks are tagged with the **OWASP Top 10 2025** categories.

**Principles.**

- **Everything in the browser is public and attacker-controlled.** Assume the attacker can read the
  bundle, the storage and the network calls, and can edit any request.
- **The server makes every authorization decision.** A client-side check is UX, nothing more.
- **Let the framework escape and sanitize.** Bind values as text. Reaching for raw HTML or a
  `bypassSecurityTrust*` call is an exception that needs a reviewer.
- **No tokens in JS-readable storage.** Use a backend-for-frontend (BFF) with an `HttpOnly` session
  cookie, as RFC 10017 (BCP 212, *OAuth 2.0 for Browser-Based Applications*) recommends.
- **Send a strict CSP** from the server, with Trusted Types where the stack supports them.
- **Keep third-party script to a minimum.** Every script on the page runs with the page's full
  privileges.

| Concern | Angular | React |
|---------|---------|-------|
| Untrusted text | `{{ value }}` interpolation (escaped) | `{value}` in JSX (escaped) |
| Untrusted HTML | `[innerHTML]`, which Angular sanitizes; never `bypassSecurityTrust*` on user data | `DOMPurify.sanitize()` then `dangerouslySetInnerHTML` |
| Untrusted URL in `href` / `src` | `[href]` is sanitized (`javascript:` neutralised), plus a scheme allowlist | Scheme allowlist before rendering (URL/href injection) |
| Session and tokens | BFF + `HttpOnly` cookie; `HttpClient` XSRF support on | BFF + `HttpOnly` cookie; the API client sends the backend's CSRF header |
| Route / button visibility | `CanMatchFn` / `CanActivateFn` guard (UX only) | Route wrapper or loader check (UX only) |
| CSP | `ngCspNonce` / `CSP_NONCE`, or `security.autoCsp` (hash-based, not with SSR) | Per-response nonce added to the `<script>` tags by the server |
| Trusted Types | `trusted-types angular …; require-trusted-types-for 'script'` | React 19.3+ passes `TrustedHTML` through; you create the policy (e.g. DOMPurify `RETURN_TRUSTED_TYPE`) |
| Script from a CDN | Bundle it via npm; otherwise `integrity` + `crossorigin` | Same |
| Random ids / nonces | `crypto.randomUUID()` / `crypto.getRandomValues()` | Same |
| Cross-window messages | Check `event.origin` against an exact value | Same |

**What the gates catch for frontend, and what is review only.**

| Gate | Catches | Does not catch |
|------|---------|----------------|
| **G1** gitleaks | Secrets committed to source, `.env*` files, config, fixtures. That includes a key hard-coded in code that ends up in the bundle | A secret injected from a CI variable at build time. It is not in the repo, but it is in the bundle |
| **G2** ESLint (the project's config) + `tsc --noEmit` | FP-02 `no-console`, FP-04 `@typescript-eslint/no-explicit-any`, FP-09, type errors. Also whatever security rules the project enables. Recommended additions to the project's config: `react/no-danger` and `react/jsx-no-script-url` from `eslint-plugin-react` (not in its recommended preset, so enable them explicitly); `eslint-plugin-no-unsanitized`, whose `method` and `property` rules cover `innerHTML`, `insertAdjacentHTML` and `document.write`; `detect-unsafe-regex` from `eslint-plugin-security` (a Node-oriented plugin: take this rule, not the whole preset); for Angular, a core `no-restricted-syntax` rule on `MemberExpression[property.name=/^bypassSecurityTrust/]` | Data flow: whether a sanitized-looking value really is safe |
| **G3-Static** Opengrep | The shipped ruleset covers only FP-05 (hard-coded credentials) and FP-10 (SQL concatenation). It finds DOM-XSS sinks only when `opengrepConfig` points at a mirrored community pack with JS/TS rules | Anything outside the configured rules |
| **G3-Static** osv-scanner | Known CVEs and licence-policy breaches in `package-lock.json` / `pnpm-lock.yaml` / `yarn.lock` | Malicious packages with no advisory yet; scripts loaded from a CDN at runtime |
| **G3-Deploy** ZAP baseline (passive) | Missing CSP, HSTS, `X-Content-Type-Options`, anti-clickjacking and `Permissions-Policy` headers; cookies without `HttpOnly` / `Secure` / `SameSite`; cross-domain script inclusion; missing SRI (warning) | Reflected or stored XSS. That needs `zapScanMode: full`, run against a disposable environment only |
| **G3-Deploy** Playwright | The journeys you write, including the negative ones: a 403 for a role that must not act, logout clears state | Anything without a test |
| **Review only** (the `sdlc-review-security` skill) | Every `bypassSecurityTrust*` / `dangerouslySetInnerHTML`; server-side authorization behind every hidden action; BFF and token handling; `postMessage` origins; redirect allowlists; PII in storage, URLs and telemetry; third-party tags; use of crypto; any weakening of the CSP (`'unsafe-inline'`, `'unsafe-eval'`) | — |

**References.** [OWASP ASVS 5.0](https://owasp.org/www-project-application-security-verification-standard/)
(V3 Web Frontend Security) · OWASP Cheat Sheets: [Cross Site Scripting Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html),
[DOM based XSS Prevention](https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html),
[Content Security Policy](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html),
[HTML5 Security](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html) ·
[OWASP Top 10 2025](https://top10.owasp.org/2025) · [Angular security guide](https://angular.dev/best-practices/security) ·
React: [`dangerouslySetInnerHTML`](https://react.dev/reference/react-dom/components/common#dangerously-setting-the-inner-html) ·
[RFC 10017](https://www.rfc-editor.org/rfc/rfc10017) · MDN: [CSP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy),
[Trusted Types API](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API).

### XSS via unsafe HTML injection

Let the framework auto-escape — never hand it raw untrusted markup. In React, avoid
`dangerouslySetInnerHTML`; if you truly must render HTML, sanitize it first (DOMPurify). In Angular,
`[innerHTML]` is **sanitized automatically** (scripts and event handlers are stripped); the hole is
`DomSanitizer.bypassSecurityTrustHtml` / `bypassSecurityTrustUrl` / `…ResourceUrl`, which switch that
protection off — never call them on data a user can influence.

```tsx
// Wrong — untrusted HTML injected verbatim
<div dangerouslySetInnerHTML={{ __html: comment }} />                           // React
this.html = this.sanitizer.bypassSecurityTrustHtml(comment);  // Angular: protection off

// Correct — render as text (auto-escaped), or sanitize if HTML is required
<div>{comment}</div>                                                            // React
<div>{{ comment }}</div>                                                        // Angular (text)
<div [innerHTML]="comment"></div>                                               // Angular (sanitized HTML)
<div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(comment) }} />
```

**CWE:** CWE-79

### Secrets in the client bundle

Anything shipped to the browser is public — never embed API keys, tokens, or signing secrets in front-end code or build-time env vars. Keep secrets server-side and reach them through a backend proxy endpoint.

```typescript
// Wrong — secret baked into the bundle, visible in DevTools
const client = new PaymentApi({ apiKey: 'sk_live_51H8x…' });
const key = process.env.REACT_APP_STRIPE_SECRET;   // still shipped to the client (CRA)
const key2 = import.meta.env.VITE_STRIPE_SECRET;   // same with Vite: every VITE_* value is public

// Correct — call your own backend; the secret stays on the server
const res = await fetch('/api/payments/charge', {
  method: 'POST',
  body: JSON.stringify({ amount }),
});
```

**CWE:** CWE-798, CWE-200

### Open redirect

Never navigate to a raw, user-controlled URL. Validate redirect targets against an allowlist (or restrict to same-origin relative paths) before routing.

```typescript
// Wrong — attacker controls where the user lands
window.location.href = params.get('returnUrl');
this.router.navigateByUrl(params.get('returnUrl')!);   // Angular

// Correct — allow only known internal paths
const target = params.get('returnUrl') ?? '/';
const safe = target.startsWith('/') && !target.startsWith('//') ? target : '/';
this.router.navigateByUrl(safe);
```

**CWE:** CWE-601

### Token storage / exposure

Tokens in `localStorage`/`sessionStorage`/IndexedDB are readable by any script, and so by any XSS.
RFC 10017 (BCP 212) also notes that no browser storage fully protects a token from code running in
the page. Use the **backend-for-frontend (BFF)** pattern, which RFC 10017 strongly recommends for
business applications, sensitive applications and anything handling personal data. A server-side
component is the confidential OAuth client: it runs the login flow, keeps the access and refresh
tokens server-side, and proxies API calls, adding the token itself. The browser holds only a session
cookie the BFF sets with `HttpOnly`, `Secure`, `SameSite=Strict` and `Path=/`, with no
`Domain` attribute and a `__Host-` name prefix.

**Fallback when no BFF is possible.** If the SPA has to be the OAuth client itself, use the
authorization code flow with PKCE. Keep the access token **in memory only** (a service field or
closure, gone on reload), make it short-lived, and refresh it through the IdP with refresh-token
rotation. The RFC requires the IdP to rotate or sender-constrain browser refresh tokens. Never put
the token in `localStorage`. Record the choice in an ADR, because this is the weaker pattern.

A cookie the browser sends on its own brings **CSRF** back into play: keep the backend's CSRF
protection on. Angular's `HttpClient` already does its half — it copies the `XSRF-TOKEN` cookie into
an `X-XSRF-TOKEN` header on mutating requests to the same origin — and Spring Security's
`csrf.spa()` issues that cookie (`java.md` → Security). Do not disable either side.

```typescript
// Wrong — token reachable by any injected script
localStorage.setItem('authToken', token);
const t = localStorage.getItem('authToken');

// Correct — BFF: login is a navigation to the BFF, which runs the OAuth flow server-side and answers
//   Set-Cookie: __Host-session=…; Path=/; Secure; HttpOnly; SameSite=Strict
window.location.assign('/bff/login');
// API calls go to the same origin; the browser attaches the cookie, the BFF attaches the token
this.http.get<Order[]>('/api/orders');                          // Angular
await fetch('/api/orders', { credentials: 'same-origin' });     // React (same-origin is the default)
// no token anywhere in JS-readable storage
```

**CWE:** CWE-522, CWE-922

### postMessage / origin validation

A `message` event can come from any window. Always verify `event.origin` against an expected value before trusting or acting on the payload, and target a specific origin when posting.

```typescript
// Wrong — trusts a message from any origin
window.addEventListener('message', (e) => applyConfig(e.data));

// Correct — check origin (and scope the send) before trusting
window.addEventListener('message', (e) => {
  if (e.origin !== 'https://trusted.example.com') return;
  applyConfig(e.data);
});
target.postMessage(payload, 'https://trusted.example.com');
```

**CWE:** CWE-346

### URL/href injection

Never build a `href`/`src` or route from untrusted input without validating the scheme — a `javascript:` (or `data:`) URL executes as script when clicked. Allow only `http`/`https` (or safe relative paths).

```tsx
// Wrong — javascript: URL runs as script on click
<a href={user.website}>Site</a>                       // user.website = "javascript:alert(1)"

// Correct — validate the scheme before rendering
const safeHref = /^https?:\/\//i.test(user.website) ? user.website : '#';
<a href={safeHref} rel="noopener noreferrer">Site</a>
```

**CWE:** CWE-79, CWE-601

### Content Security Policy & Trusted Types

A strict CSP limits the damage when an XSS slips through (A02:2025, A05:2025). The rules:

- **Nonce-based `script-src`.** A fresh random nonce per response; no `'unsafe-inline'` or
  `'unsafe-eval'` for scripts.
- **`object-src 'none'`.**
- **`base-uri`:** `'none'`, or `'self'` when `index.html` carries a `<base href>`, as an Angular app
  does.
- **`frame-ancestors`** against clickjacking.
- **Send it from the server or CDN as a response header.** Browsers ignore `frame-ancestors` in a
  `<meta>` policy, and a nonce must change on every response. A CDN that caches the HTML would
  repeat the same nonce.
- **Roll out with `Content-Security-Policy-Report-Only`** first, then enforce.

**Trusted Types** (`require-trusted-types-for 'script'`) make DOM sinks such as `innerHTML` reject
plain strings, so only values created by an allowlisted policy get through. MDN lists them as
Baseline 2026.

- **Angular** supports both. For the nonce, set `ngCspNonce="…"` on the root element in a
  server-templated `index.html`, or provide the `CSP_NONCE` token. If there is no server to
  template the page, `security.autoCsp: true` in `angular.json` makes the CLI emit a hash-based
  policy. That policy is a `<meta>` tag and covers scripts only; it does not work with SSR. Send
  `frame-ancestors` and the rest in a header anyway. Angular's Trusted Types policy names are
  `angular` (always), `angular#bundler` (lazy-loaded chunks) and `angular#unsafe-bypass` (only if the
  app calls `bypassSecurityTrust*`; needing it is a review flag in itself).
- **React** creates no policy of its own. Since React DOM 19.3, a `TrustedHTML` value passed as
  `__html` reaches the DOM unconverted, so sanitize with a policy: DOMPurify's `RETURN_TRUSTED_TYPE`
  uses its `dompurify` policy, or create your own with `trustedTypes.createPolicy`. On React below
  19.3 the value is turned back into a string, and the only option is a sanitizing policy named
  `default`. Check that the bundler's chunk loader works under Trusted Types (webpack:
  `output.trustedTypes`).

```html
<!-- Wrong — allowlist policy in a <meta>: inline script and eval allowed, frame-ancestors ignored -->
<meta http-equiv="Content-Security-Policy"
      content="script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.example.com; frame-ancestors 'none'">
```

```http
# Correct — response headers, one line each, a new nonce per response
# Angular (index.html: <app-root ngCspNonce="{nonce}"></app-root>)
Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'nonce-{nonce}'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; require-trusted-types-for 'script'; trusted-types angular angular#bundler
# React (the server adds nonce="{nonce}" to every <script> tag in index.html)
Content-Security-Policy: script-src 'nonce-{nonce}' 'strict-dynamic'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'; trusted-types dompurify
```

```tsx
// Correct — React 19.3+: the sanitizer returns TrustedHTML, which React passes through unchanged
const markup = { __html: DOMPurify.sanitize(comment, { RETURN_TRUSTED_TYPE: true }) };
<div dangerouslySetInnerHTML={markup} />
```

**CWE:** CWE-79, CWE-693, CWE-1021

### Third-party scripts & dependencies

Every dependency and every script tag runs with the page's full privileges (A03:2025 Software
Supply Chain Failures). The rules:

- **Commit the lockfile, and have CI install with `npm ci`.** It installs exactly the lockfile and
  fails if `package.json` disagrees with it.
- **Pin exact versions** (`save-exact=true` in `.npmrc`).
- **Bundle libraries from npm** rather than loading them from a CDN. Anything that must come from a
  CDN is pinned to a version and carries `integrity` plus `crossorigin="anonymous"`; without CORS,
  the browser refuses an `integrity` check.
- **No runtime loading of scripts** whose URL comes from config, a tag manager or a third party.
- **Review analytics and tag managers like code.** Whoever controls the container can run any script
  on your page, including on the login and payment screens.
- **No new dependency without an ADR** (`AGENTS.md`).
- **osv-scanner in G3-Static** checks the lockfile for known CVEs and licences. It cannot see a
  script loaded from a CDN at runtime.

```html
<!-- Wrong — floating version, no integrity: whoever controls the CDN path controls your page -->
<script src="https://cdn.example.com/widget@latest/widget.js"></script>
```

```typescript
// Wrong — script URL chosen at runtime by config or a tag manager
const s = document.createElement('script');
s.src = config.widgetUrl;
document.head.appendChild(s);
```

```html
<!-- Correct — prefer `npm ci` + a bundled import; if a CDN is unavoidable, pin and verify -->
<script src="https://cdn.example.com/widget@4.2.1/widget.js"
        integrity="sha384-{hash of that exact file}"
        crossorigin="anonymous"></script>
```

**CWE:** CWE-829, CWE-1104, CWE-353

### Client-side authorization

Hiding a button, a menu item or a route (an Angular `CanMatchFn` / `CanActivateFn` guard, a React
route check) is UX, not security (A01:2025). Anyone can call the API directly. The server
authorizes every request from the session's identity and decides on its own. Never send a role, a
permission or an "is admin" flag from client state as something the server should trust. Never let
a client-side check be the only thing between a user and an action.

```typescript
// Wrong — the guard is the only check, and the request tells the server who is asking
export const adminGuard: CanMatchFn = () => inject(Session).role() === 'admin';
this.http.post('/api/users/42/role', { role: 'admin', requestedBy: { role: this.session.role() } });

// Correct — the guard only shapes the UI; the server decides from the session and answers 403
export const adminGuard: CanMatchFn = () =>
  inject(Session).can('users:admin') || inject(Router).createUrlTree(['/forbidden']);
this.http.post('/api/users/42/role', { role: 'admin' });        // 403 unless the session may do this
```

```tsx
// React — the same: hiding is cosmetic, /api/admin/* still rejects non-admins
{session.can('users:admin') && <AdminMenu />}
```

The permissions the UI uses for hiding come from the server (e.g. a `/api/me` response). Handle the
server's 403 gracefully (Error Handling recipe). Cover it with a Playwright test that calls the
action as a user who must not have it.

**CWE:** CWE-602, CWE-285

### Sensitive data in the browser

Keep PII and secrets out of `localStorage`, `sessionStorage`, IndexedDB and URLs. A URL leaks
through browser history, server and proxy logs, and the `Referer` header. The rules:

- **Send sensitive values in a `POST` body**, not a query string.
- **Hold them in memory** (a signal or store) only for as long as the screen needs them.
- **Set `Referrer-Policy`** to `strict-origin-when-cross-origin` or stricter (`same-origin`,
  `no-referrer`).
- **Clear state on logout.** Reset the stores and caches (TanStack Query `queryClient.clear()`, the
  SignalStores). Have the logout response send `Clear-Site-Data: "cache", "cookies", "storage"`.
- **Scrub error-tracking and analytics payloads before they leave the browser.** For Sentry, that
  means `sendDefaultPii: false` and a `beforeSend` scrubber. Never attach form values or store
  snapshots.

```typescript
// Wrong — PII in the URL and in persistent storage; raw form state sent to error tracking
this.router.navigate(['/search'], { queryParams: { taxId: form.taxId } });
localStorage.setItem('profile', JSON.stringify(profile));
Sentry.captureException(err, { extra: { formValue: form } });

// Correct — POST body, in-memory state, scrubbed telemetry
this.http.post<SearchResult>('/api/search', { taxId: form.taxId });
this.profile.set(profile);                                      // gone on reload and on logout
Sentry.init({ dsn, sendDefaultPii: false, beforeSend: scrubPii });
```

**CWE:** CWE-359, CWE-200, CWE-598

### Regular-expression DoS (ReDoS)

A validation regex with nested or overlapping quantifiers can backtrack exponentially. One crafted
input then freezes the tab, or the server, if the same pattern is shared with it. Avoid nested
quantifiers (`(a+)+`, `(\w*)*`) and overlapping alternations, and bound the input length before
matching (`maxLength` on the field and in the check). Prefer the framework's validators
(`email()`, `Validators.email`) to a home-grown pattern. The server validates again anyway. Client
validation is for the user. `detect-unsafe-regex` (G2, if the project enables it) flags the obvious
cases.

```typescript
// Wrong — nested quantifier: "aaaaaaaaaaaaaaaaaaaaaaaaaaaa!" takes exponential time
const REFERENCE = /^([A-Za-z0-9]+)*-\d+$/;
const ok = REFERENCE.test(value);

// Correct — no nested quantifier, length bounded first
const REFERENCE = /^[A-Za-z0-9]{1,32}-\d{1,10}$/;
const ok = value.length <= 43 && REFERENCE.test(value);
```

**CWE:** CWE-1333

### Cryptography in the browser

Do not implement crypto in the frontend to "protect" data from the user (A04:2025). The user owns
the browser, so the key, the code and the plaintext are all theirs to read. Do the protection on
the server. If crypto is genuinely needed in the browser (for example, end-to-end encryption whose
keys never leave the device), use the Web Crypto API (`crypto.subtle`, secure contexts only) with
standard algorithms. Never hand-roll or copy an implementation. Generate ids, nonces and tokens with
`crypto.randomUUID()` or `crypto.getRandomValues()`, never `Math.random()`. Never ship a key in the
bundle.

```typescript
// Wrong — predictable "random" ids, and a key in the bundle that anyone can read
const nonce = Math.random().toString(36).slice(2);
const KEY = 'k3y-in-the-bundle';
localStorage.setItem('cart', encrypt(JSON.stringify(cart), KEY));

// Correct — CSPRNG for ids; Web Crypto with a generated, non-extractable key when crypto is needed
const id = crypto.randomUUID();
const nonceBytes = crypto.getRandomValues(new Uint8Array(16));
const key = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
const iv = crypto.getRandomValues(new Uint8Array(12));
const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, data);
```

**CWE:** CWE-327, CWE-330, CWE-321

---

## 3. Common Pitfalls

| Pitfall | Why It Hurts | Do This Instead |
|---------|-------------|-----------------|
| **Angular:** Subscribing in components without cleanup | Memory leaks, stale state | Use `async` pipe, `takeUntilDestroyed()`, or signals |
| **Angular:** Importing full modules instead of standalone | Bloated bundles | Use standalone components with fine-grained imports |
| **Angular:** Relying on zone.js to refresh the view (state in plain fields, `setTimeout` to "trigger" change detection) | Zoneless + OnPush apps simply do not update | Hold view state in signals; `computed()` for derived values |
| **Angular:** `effect()` that writes another signal | Glitches, loops, hard-to-trace updates | `computed()` or `linkedSignal()` |
| **Angular:** Mutating a signal's array/object in place (`orders().push(x)`) | Readers are never notified | `update(list => [...list, x])` |
| **Angular:** API URLs in `environment.prod.ts` | One build per environment; prod bundle differs from the tested one | Runtime `config.json` (App Config recipe) |
| **React:** Fetching in `useEffect` without cleanup | Race conditions, state updates on unmounted | Use TanStack Query or AbortController |
| **React:** Prop drilling >3 levels | Fragile refactoring, noisy re-renders | Extract context or use Zustand |
| **Both:** Inline styles for theme values | Can't switch themes, inconsistent | Use CSS variables from design tokens |
| **Both:** Missing `aria-*` attributes on interactive elements | Fails WCAG 2.2 AA, excludes users | Always add `role`, `aria-label`, `aria-live` |
| **Both:** No error boundaries / fallback UI | White screen of death on JS errors | Wrap feature boundaries with error catch |
| **Both:** Large bundle from barrel imports | Tree-shaking defeated | Use direct imports for large libs |

---

## 4. Integration with the SDLC Framework

### Specs → Code
- Spec screen wireframes → component tree decomposition
- Spec field definitions → form controls with matching validation
- Spec user flows → route structure and navigation guards

### OpenAPI Alignment
- The contract is `docs/api/openapi.yaml` (the same file the backend serves — `AGENTS.md`).
- **Angular:** generate typed services + models with `ng-openapi-gen` (or `orval` with its Angular
  client) into `src/app/core/api/`. **React:** types with `openapi-typescript`, or hooks with `orval`.
- Feature code (`order-api.ts`, hooks) consumes the generated types — no hand-written DTO copies.
- CI regenerates on a contract change and fails on an uncommitted diff.

### Test ↔ test_preview Mapping
- Spec acceptance scenarios → integration tests (Testing Library)
- Spec edge cases → unit tests for hooks/services
- Spec accessibility requirements → axe-core automated checks

### ADR Compliance
- State management choice documented in ADR and enforced in CI lint rules
- CSS architecture (tokens vs utility-first) governed by ADR

### CI Integration
The shared gates run lint, tests and E2E — the project adds only the client generation check:

- **G1** runs the unit tests with coverage on changed lines: `ng test --watch=false --coverage
  --coverage-reporters=cobertura` for an Angular workspace, Jest or Vitest directly for React.
- **G2** runs ESLint (the project's config, e.g. `angular-eslint`) and `tsc --noEmit` on changed files.
- **G3-Deploy** runs Playwright against staging (the `sdlc-write-tests` skill).

```yaml
# Project build step — fail if the generated client is out of date
- run: npx ng-openapi-gen --input docs/api/openapi.yaml --output src/app/core/api && git diff --exit-code src/app/core/api
```
