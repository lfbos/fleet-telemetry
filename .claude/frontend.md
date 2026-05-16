# Frontend Conventions

React 19 · TypeScript (strict) · Vite 5+ · Redux Toolkit + RTK Query · react-redux 9+ · Tailwind v3+ · pnpm · Vitest + Playwright

## Project Layout

```
frontend/src/
├── components/             # Reusable UI (presentational)
├── features/<feature>/
│   ├── <feature>Slice.ts   # Redux slice (client state)
│   ├── <feature>Api.ts     # RTK Query endpoints
│   └── components/
├── app/
│   ├── store.ts            # Redux store
│   └── hooks.ts            # Typed useAppDispatch, useAppSelector
├── hooks/                  # Custom hooks
├── lib/                    # api client, utils, api-types.ts
├── pages/                  # Route-level
└── main.tsx
```

## Components

- Functional components only. No class components.
- Props typed via `interface`, not `type`.
- Co-locate: `Button/index.tsx`, `Button/Button.test.tsx`.
- **Named exports**, not default — easier refactors.
- React 19: `ref` is a regular prop. **Never use `forwardRef` in new components.**

## React 19 features to prefer

- **`useActionState`** for form submissions with pending/error states (replaces manual `useState` for loading/error).
- **`useOptimistic`** for optimistic UI updates paired with RTK Query mutations.
- **`use()`** for reading promises/context inside conditionals.
- **`useFormStatus`** for children reading parent form submission state without prop drilling.
- **Document metadata as JSX** (`<title>`, `<meta>` directly in components) instead of helmet libraries.

## State Management — Redux Toolkit

Split by responsibility:

- **Server state → RTK Query** in `<feature>Api.ts`. Never raw `fetch` or `useEffect`-based fetching.
- **Client/UI state → `createSlice`** in `<feature>Slice.ts`. Only state that survives across components.
- **Local state → `useState`**. Don't put everything in Redux.
- **Form state → `react-hook-form` + `zod` resolvers**, not Redux. Pair with `useActionState` for submission flow.

Rules:

- Use **typed hooks** from `app/hooks.ts`. Never the untyped `useDispatch` / `useSelector`.
- One slice per feature, colocated. No god-slices.
- Selectors next to the slice. Use `createSelector` for memoized derived state.

```typescript
// app/store.ts
import { configureStore } from '@reduxjs/toolkit';
import { ordersApi } from '@/features/orders/ordersApi';
import ordersReducer from '@/features/orders/ordersSlice';

export const store = configureStore({
  reducer: {
    orders: ordersReducer,
    [ordersApi.reducerPath]: ordersApi.reducer,
  },
  middleware: (gdm) => gdm().concat(ordersApi.middleware),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
```

```typescript
// app/hooks.ts
import { useDispatch, useSelector, type TypedUseSelectorHook } from 'react-redux';
import type { RootState, AppDispatch } from './store';

export const useAppDispatch: () => AppDispatch = useDispatch;
export const useAppSelector: TypedUseSelectorHook<RootState> = useSelector;
```

```typescript
// features/orders/ordersApi.ts
import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';
import type { OrderOut } from '@/lib/api-types';

export const ordersApi = createApi({
  reducerPath: 'ordersApi',
  baseQuery: fetchBaseQuery({ baseUrl: '/api/' }),
  tagTypes: ['Order'],
  endpoints: (builder) => ({
    listOrders: builder.query<OrderOut[], void>({
      query: () => 'orders',
      providesTags: ['Order'],
    }),
  }),
});

export const { useListOrdersQuery } = ordersApi;
```

## API Client / Types

- Generate TypeScript types from Django Ninja's OpenAPI: `make fe-api-types`.
- RTK Query endpoints consume those types. **Do not maintain hand-written DTO types.**

## Styling

- Tailwind utility classes only. No custom CSS files except `index.css` (Tailwind base/components/utilities).
- For repeated patterns, extract to a component, not `@apply`.
- Use `clsx` (or `cn` helper) for conditional classes.
- Tailwind config: extend `theme`, do not override.

## TypeScript

- `strict: true` always.
- No `any`. Use `unknown` and narrow.
- `interface` for object shapes; `type` for unions/intersections.
- `as const` for literal arrays/objects that should not widen.

## Testing

- **Vitest + React Testing Library** for unit tests.
- Query by accessible role: `getByRole('button', { name: /submit/i })`, not `data-testid` unless necessary.
- `data-testid` only when no semantic alternative exists.
- Wrap components-under-test in a `<Provider store={...}>` helper for Redux state.
- **Playwright for E2E**; one spec per user-facing feature.

## Gotchas

- React 19 Strict Mode still double-invokes effects in dev — design effects to be idempotent.
- `useRef` in React 19 requires an initial value: `useRef<T>(null)` is fine, `useRef<T>()` is a type error.
- `react-redux` must be 9.x+ for React 19 — older versions log warnings and may break.
- RTK Query caches by default; mutations must set `invalidatesTags` correctly or the UI shows stale data.
- Redux DevTools auto-enables in dev via `configureStore`; verify disabled in prod builds.
- Tailwind v3 doesn't purge string-concatenated class names: `bg-${color}-500` won't work. Use full class names or a safelist.
