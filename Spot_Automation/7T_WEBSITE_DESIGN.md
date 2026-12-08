# 7T Website Design

Phase: Phase 1 — Audit and Design Only.

Source of truth: `Landpage.md`.

Status: This document is the only file created in this phase. Application source files were inspected but not modified. Implementation must not begin until the design is explicitly approved.

## 1. Project Understanding

7T is a technology company building practical software products through engineering, AI, and automation. Its current product is an automated cryptocurrency spot trading platform.

The public website must explain the product clearly, build trust with transparent product and security information, present subscription plans, introduce the company and founder, provide contact information, and convert visitors into registered users.

The website language is English. The public brand is always **7T**. It must not be expanded, replaced, or paired with unsupported achievements, testimonials, customer counts, performance claims, partnerships, or results.

The website must communicate one product truth everywhere:

> Users create a 7T account, connect their Binance account, and let 7T manage the predefined automated spot trading process.

Binance connection is mandatory. Manual trading configuration is not required.

## 2. Product Explanation

### What 7T does

7T provides automated cryptocurrency spot trading through Binance. The system monitors the market and executes predefined Buy Low & Sell High strategies across more than 10 cryptocurrencies. Trading operates automatically 24 hours a day, 7 days a week.

### Binance account connection

Users connect their own Binance accounts using API credentials. Their funds remain in their Binance accounts, and spot orders are executed on Binance. 7T's trading system operates on 7T infrastructure and communicates with Binance through its API.

Required security communication:

- Binance API connection is mandatory.
- Only spot-trading API permissions should be enabled.
- Withdrawal permission must remain disabled.
- 7T does not require users to transfer funds into a 7T wallet.
- Users retain control of their Binance accounts.
- No official Binance partnership or endorsement may be claimed.

### Automatic trading configuration

Users do not manually configure:

- Trading pairs or supported coins.
- Trading strategies.
- Indicators.
- Stop Loss or Take Profit.
- Trading parameters.
- Trading execution settings.

These are predefined and managed by 7T. The public site must never present Binance connection and manual configuration as the same thing.

### Scope limits

- Spot trading only.
- No futures or leveraged trading.
- No guaranteed profits.
- No risk-free claims.
- No fabricated balances, charts, returns, testimonials, or account statistics.

## 3. Website Goals

1. Explain what 7T does.
2. Show how automated spot trading works.
3. Explain why Binance connection is required.
4. Explain that trading configurations are automatic.
5. Present the subscription plans clearly.
6. Build trust through transparent product and security information.
7. Introduce the company and founder.
8. Provide contact information.
9. Encourage visitors to create an account.
10. Provide access to Login and Sign Up.

Secondary quality goals: professional, clear, trustworthy, responsive, consistent, easy to navigate, conversion-focused, accurate, and consistent with the existing application.

## 4. Sitemap

Public pages to design for the later approved implementation phase:

| Route | Purpose | Current state |
| --- | --- | --- |
| `/` | Homepage / primary conversion page | Exists only as redirect to `/dashboard` |
| `/about` | About 7T and founder | Missing |
| `/pricing` | Subscription plans and disclaimers | Missing |
| `/contact` | Contact details; no form unless separately approved | Missing |
| `/login` | Existing Supabase login, redesigned | Exists |
| `/signup` | Supabase registration | Missing |

Authenticated pages that must remain intact:

- `/dashboard`
- `/trading`
- `/automation`
- `/exchanges`
- `/subscriptions`
- `/notifications`
- `/users`
- `/admin`

The authenticated URL structure must not change. The public pages must be added around it without breaking the existing dashboard, APIs, auth, role sync, or data flows.

## 5. Navigation Design

### Public header

Items:

- 7T logo/wordmark
- Home
- How It Works
- Pricing
- About
- Contact
- Login
- Get Started

Behavior:

- `Home` → `/`
- `How It Works` → `/#how-it-works`
- `Pricing` → `/pricing`
- `About` → `/about`
- `Contact` → `/contact`
- `Login` → `/login`
- `Get Started` → `/signup` unless signup implementation is separately postponed
- `7T` logo → `/`

Design requirements:

- Professional 7T wordmark, no icon-only identity unless paired with the wordmark.
- Simple desktop navigation with generous spacing.
- `Get Started` is the only primary CTA in the header.
- Active state for the current route.
- `How It Works` active state when the homepage hash section is targeted.
- Responsive mobile navigation with an accessible open/close button and focus handling.
- Public header/footer must not show the authenticated sidebar.

### Public footer

Include:

- 7T logo and short company description.
- Home, About, Pricing, Contact, Login, Sign Up.
- Terms of Service, Privacy Policy, Risk Disclosure.
- Cryptocurrency trading risk disclaimer.

The destination and copy for Terms of Service, Privacy Policy, and Risk Disclosure are not supplied in `Landpage.md`; they require founder approval before Phase 2 can turn them into real pages or external links.

## 6. Homepage Section-by-Section Design

### Section 1 — Navigation

Use the public header from section 5. Keep it fixed or sticky only if it does not obscure content on mobile.

### Section 2 — Hero

Content must match the specification:

- Headline: **Smarter Spot Trading. Automated 24/7.**
- Supporting headline: **Let Technology Handle the Trading Process.**
- Description: 7T automates cryptocurrency spot trading through Binance, monitoring the market and executing predefined Buy Low & Sell High strategies across more than 10 cryptocurrencies.
- Primary CTA: **Get Started**
- Secondary CTA: **Explore How It Works**

CTA targets:

- `Get Started` → `/signup`
- `Explore How It Works` → `/#how-it-works`

Visual direction:

- Two-column desktop layout: copy on the left, illustrative dashboard preview on the right.
- The preview should use static, clearly illustrative trading UI: chart lines, status labels, automation activity, and exchange connection state.
- No real or invented balances, profits, percent returns, customer data, or performance history.
- Subtle motion only: e.g. a slow chart trace or gentle card elevation, respecting `prefers-reduced-motion`.
- Mobile: copy first, preview below, no horizontal overflow.

### Section 3 — Product Introduction

Title: **Automated Trading Without the Daily Manual Work**

Body: 7T helps users automate their spot trading process. Instead of constantly monitoring charts and manually managing trading configurations, users connect their Binance accounts and let the 7T system handle its predefined trading process.

Emphasize with a compact feature list:

- Automated market monitoring.
- Automatic trading execution.
- Predefined trading configurations.
- Binance Spot integration.
- Continuous operation.

### Section 4 — Key Benefits

Use a responsive card grid with exactly the six specified benefits:

1. **24/7 Automated Trading** — The system continuously monitors the market and operates automatically.
2. **10+ Supported Cryptocurrencies** — The platform supports more than 10 cryptocurrencies.
3. **Buy Low & Sell High** — The trading system follows its predefined trading approach.
4. **No Manual Trading Configuration** — Users do not need to select trading pairs, indicators, strategies, Stop Loss, or Take Profit settings.
5. **Binance Spot Integration** — Trading is executed through the user's connected Binance account.
6. **Less Manual Work** — Users do not need to continuously monitor charts or manually execute every trade.

Do not imply guaranteed profits or risk-free trading.

### Section 5 — How It Works

Title: **Start Automated Trading in Three Simple Steps**

This section must contain exactly three steps.

1. **Create Your 7T Account** — Users register and access their personal dashboard.
2. **Connect Your Binance Account** — Users connect through API credentials. Funds remain in Binance, Binance executes spot orders, and 7T communicates through the Binance API. Security note: only enable permissions required for spot trading; withdrawal permission must remain disabled.
3. **Automated Trading** — Once the subscription is active and Binance is connected, 7T handles market monitoring, supported cryptocurrency selection, predefined strategies, Stop Loss and Take Profit, and trading execution.

Do not add a separate manual configuration step. Do not remove Binance connection.

### Section 6 — Binance Integration

Title: **Connected to Binance. Powered by 7T Automation.**

Explain:

- Binance is where users hold funds and where spot orders are executed.
- 7T provides the automated trading system on 7T infrastructure.
- The systems communicate through API credentials.

Visual flow:

> User's Binance Account → Binance API → 7T Trading System → Automated Spot Orders on Binance

Security points:

- Binance account connection is required.
- API credentials are used for integration.
- Withdrawal permission is not required.
- Users retain control of their Binance accounts.

Do not suggest that the trading system runs inside Binance. Do not claim an official partnership.

### Section 7 — Pricing Preview

Title: **Simple and Transparent Pricing**

Display three cards with consistent content:

| Plan | Price | Includes | CTA |
| --- | --- | --- | --- |
| 10-Day Plan | $5 USDT | 10 days of access, automated spot trading, Binance integration, predefined trading configuration | Get Started |
| 20-Day Plan | $10 USDT | 20 days of access, automated spot trading, Binance integration, predefined trading configuration | Get Started |
| 30-Day Plan | $15 USDT | 30 days of access, automated spot trading, Binance integration, predefined trading configuration | Get Started |

The 20-Day Plan may be marked as popular.

Do not display a wallet address, blockchain network, payment instructions, or verification procedure on the public page. The later implementation phase must use static, approved content for these cards unless founder-approved dynamic plan data is supplied.

### Section 8 — Trust & Security

Title: **Automation With Security in Mind**

Content:

- Users connect their own Binance accounts.
- Trading takes place through Binance Spot.
- API permissions should be restricted to what is necessary.
- Withdrawal permission must remain disabled.
- Users retain control over their Binance accounts.

Risk disclaimer:

> Cryptocurrency trading involves financial risk. Losses are possible, and automated trading does not guarantee profits. Past performance does not guarantee future results.

Add a clear spot-only statement. Do not advertise futures or leveraged trading.

### Section 9 — Final Call to Action

- Headline: **Ready to Automate Your Spot Trading?**
- Description: Connect your Binance account and let 7T handle the automated trading process.
- Primary CTA: **Create Your Account** → `/signup`
- Secondary CTA: **View Pricing** → `/pricing`

### Section 10 — Footer

Use the public footer from section 5.

## 7. About Page Design

### Section 1 — About 7T

Headline: **Building Practical Technology Through Software and Automation**

Body: 7T is a technology company focused on building practical software products through engineering and automation. Its automated spot trading platform combines software engineering and trading automation to simplify systematic cryptocurrency trading.

### Section 2 — What We Build

Use four restrained cards:

- Software Engineering.
- AI and Automation.
- Practical Technology Products.
- Automated Systems.

Keep the language factual and avoid unsupported claims.

### Section 3 — Founder

Display:

- **Abdullahi Isse**
- Founder & Developer
- Full-Stack Software Engineer | AI Engineer | DevOps Engineer
- Abdullahi Isse is a software engineer focused on building practical technology products through software engineering, AI, and automation.

Use a neutral geometric placeholder or monogram. Do not generate or imply a fake founder photograph.

## 8. Pricing Page Design

Purpose: dedicated, clear pricing page consistent with the homepage preview.

Required content:

- All three plans: 10 Days — $5 USDT, 20 Days — $10 USDT, 30 Days — $15 USDT.
- Duration and USDT price shown clearly.
- Each plan states:
  - Automated spot trading.
  - Binance integration.
  - Predefined trading configuration.
- Binance connection is required.
- Trading configurations are managed automatically.
- Link to How It Works: `/#how-it-works`.
- Trading risk disclaimer.

CTA behavior:

- Primary CTA: **Get Started** → `/signup`.
- Do not expose payment instructions, wallet address, network, or verification details.
- Keep exact price and duration consistency with the homepage.

## 9. Contact Page Design

Create a simple professional contact page with:

- Founder: Abdullahi Isse.
- WhatsApp: +252907110962, with a WhatsApp contact link built from that provided number.
- Email: isse64807@gmail.com, using a `mailto:` link.
- A short, factual contact section.

Do not include a contact form in the approved Phase 2 scope unless a backend endpoint/storage/mail path is separately approved. Do not invent a company address or social media accounts.

## 10. Login Page Design

Preserve existing Supabase authentication and backend contracts.

Required fields and features:

- Email.
- Password.
- Show/hide password.
- Forgot password.
- Login button.
- Loading state.
- Validation messages.
- Authentication error messages.
- Link to Sign Up.
- No Full Name field.

Design direction:

- Centered single-column card on dark background.
- 7T wordmark above the form.
- Use existing `Button`, `Card`, and `Input` primitives.
- Keep the current `supabase.auth.signInWithPassword` flow.
- Keep redirect to `/dashboard` after successful sign-in.
- Keep the existing configuration warning when Supabase env vars are missing.

Open gap: no forgot-password flow exists in the repository today. The UI can be designed, but Phase 2 needs approval for the exact Supabase recovery behavior and redirect URL.

## 11. Sign Up Page Design

Design a simple registration experience consistent with login.

Fields:

- Email.
- Password.
- Confirm Password only if required by the final approved Supabase flow.
- No Full Name field.

Features:

- Password visibility toggle.
- Password guidance.
- Validation.
- Loading state.
- Authentication error handling.
- Email verification flow if already supported.
- Link to Login.

Design direction:

- Same centered card and form primitives as login.
- Use Supabase client-side registration as the intended auth path; do not add a new backend registration contract.
- Keep the existing session synchronization in `frontend/src/app/providers.tsx`.

Open gaps: `/signup` does not exist, no registration flow is implemented today, and no email verification redirect URL is documented.

## 12. Visual Design System

### Color direction

Keep the existing CSS-variable architecture in `frontend/src/app/globals.css` and `frontend/tailwind.config.ts`, but adjust public-facing values to the specified premium blue/cyan palette in Phase 2.

| Token | Direction |
| --- | --- |
| Background | Deep navy / near-black |
| Secondary background | Dark charcoal |
| Card background | Slightly lighter dark surface |
| Primary accent | Blue |
| Secondary accent | Cyan |
| Main text | Off-white |
| Secondary text | Muted gray |
| Success | Restrained green |
| Warning | Amber |
| Error | Red |

Rules:

- Use colors consistently through Tailwind theme tokens.
- Avoid excessive gradients, neon effects, and unnecessary glowing borders.
- Current primary is green (`143 65% 48%`); the public design should move to blue while preserving dashboard readability.

### Typography

- Use a modern, professional sans-serif.
- Existing system sans-serif stack is acceptable unless a font is explicitly approved.
- Strong clear headlines, readable body text, consistent hierarchy, and controlled line length.
- Do not add font packages in Phase 2 without approval.

### Components

Use and extend the existing style layer:

- Navigation: new public header component.
- Buttons: reuse `frontend/src/components/ui/button.tsx`.
- Cards: reuse `frontend/src/components/ui/card.tsx`.
- Inputs: reuse `frontend/src/components/ui/input.tsx`.
- Badges/alerts: reuse `frontend/src/components/ui/badge.tsx` and `data-state.tsx` where appropriate.
- Forms: use existing `Input`, `Button`, and `cn` helper patterns.
- Footer: new public footer component.
- Section headings: new lightweight section heading component.
- Dashboard preview: new static illustrative component; do not reuse live authenticated data on public pages.

### Layout and motion

- Consistent max-width containers.
- Generous section spacing.
- Responsive grids for benefits, pricing, and steps.
- Clean alignment and predictable section transitions.
- Subtle motion only, disabled or reduced under `prefers-reduced-motion`.
- No new component library or duplicate design system.

## 13. Responsive Design Strategy

Targets: desktop, laptop, tablet, and mobile.

Rules:

- Public header collapses into an accessible mobile menu.
- Hero becomes single-column on small screens.
- Dashboard preview stacks below hero copy and must not overflow horizontally.
- Benefit cards: 3 columns desktop, 2 columns tablet, 1 column mobile.
- Pricing cards: 3 columns desktop/laptop, stacked or horizontally scrollable only if accessible on mobile; stacked is preferred.
- Three-step flow: horizontal desktop, vertical mobile.
- Forms remain full-width with comfortable tap targets.
- Footer columns collapse into readable groups.
- Use semantic landmarks, visible focus states, descriptive link text, and sufficient color contrast.
- Verify at common widths: 375px, 768px, 1024px, and 1440px.

## 14. Reusable Component Plan

Add only components needed by the public site; reuse existing primitives wherever possible.

| New component | Purpose | Reuses |
| --- | --- | --- |
| `PublicHeader` | Public navigation and mobile menu | `Button`, `cn`, `7TMark` |
| `PublicFooter` | Footer links and risk disclaimer | `7TMark` |
| `7TMark` | Consistent 7T wordmark | Tailwind typography |
| `MarketingSection` | Consistent section container and heading spacing | `cn` |
| `HeroPreview` | Static illustrative trading dashboard preview | `Card`, `Badge`, Tailwind |
| `FeatureCard` | Benefits and What We Build cards | `Card` |
| `StepCard` | Three-step flow and Binance flow | `Card` |
| `PublicPricingCard` | Static pricing cards using approved spec content | `Card`, `Button`, `Badge` |
| `AuthCard` | Shared login/signup shell | `Card`, `Input`, `Button` |
| `PasswordInput` | Password visibility toggle | `Input`, `Button` |
| `RiskDisclaimer` | Shared trading risk copy | Typography tokens |

Existing authenticated feature components such as `plan-card.tsx`, payment forms, exchange credential forms, and dashboard panels must remain for the authenticated workspace. Public pricing should not reuse the live `PlanCard` because it displays backend/network/payment-oriented details and depends on seeded plans.

## 15. Existing Implementation Audit

### Stack and structure

- Frontend: Next.js 15.1.6 App Router, React 19, TypeScript 5.7.3 strict mode, Tailwind CSS 3.4.17, Zustand 5, TanStack Query 5, Supabase JS 2, Lucide icons, Sentry.
- Frontend scripts in `frontend/package.json`: `dev`, `build`, `start`, `lint`, `typecheck`. There is no frontend test script or test framework.
- Backend: FastAPI, SQLAlchemy, PostgreSQL, Redis, Temporal, CoinMarketCap, Binance, BSC/USDT transaction verification, Sentry, Prometheus.
- There are local shadcn-style UI primitives in `frontend/src/components/ui`, not a separate shadcn dependency.
- UI utilities are centralized through `frontend/src/lib/utils.ts` using `clsx`, `tailwind-merge`, and `cva`.
- No `public/` assets, image files, or font files exist in the frontend.
- No `middleware.ts`, route handlers, or public layout groups exist.

### Routes and pages

- `frontend/src/app/page.tsx` redirects `/` to `/dashboard`.
- Authenticated routes exist for dashboard, trading, automation, exchanges, subscriptions, notifications, users, and admin.
- `frontend/src/app/login/page.tsx` exists with email/password fields, Supabase sign-in, loading/error states, and redirect to `/dashboard`.
- `/signup`, `/about`, `/pricing`, and `/contact` do not exist.
- `frontend/src/components/app-shell.tsx` wraps all routes except `/login` with the authenticated sidebar/header shell. A public homepage added directly under `/` would inherit the dashboard shell and must be separated in Phase 2.

### Layout and styling

- `frontend/src/app/layout.tsx` sets metadata to `Crypto V2 Trading` and wraps children in `Providers` plus `AppShell`.
- `frontend/src/app/globals.css` defines the dark CSS variables.
- `frontend/tailwind.config.ts` maps those variables to Tailwind color tokens.
- Current visual identity is generic dark app workspace with green primary, not the requested blue/cyan premium 7T identity.
- Current app shell and login display `Crypto V2`; public brand must become `7T`.

### Authentication

- `frontend/src/lib/supabase.ts` creates the Supabase client from `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`.
- `frontend/src/app/providers.tsx` syncs Supabase sessions into Zustand and fetches role from `/api/v2/authorization/me`.
- `frontend/src/stores/auth-store.ts` stores token, role, and readiness.
- `frontend/src/lib/api.ts` attaches the bearer token and unwraps the API response envelope.
- Backend auth routes in `backend/app/features/authentication/routes.py` only expose `/me` and `/me/trading-eligibility`; there is no backend registration/login/logout/password-reset endpoint.
- Backend validates Supabase JWTs but does not own the login flow.

### Subscription and payments

- Public plan endpoint exists: `GET /api/v2/subscriptions/plans`.
- Admin plan create/update/status endpoints and authenticated subscription/payment endpoints exist in `backend/app/features/subscriptions/routes.py`.
- `backend/app/alembic/versions/0001_initial.py` seeds only `trading_pairs`; subscription plans are not seeded. Public `/plans` can be empty until an admin creates active plans.
- Existing `frontend/src/features/subscriptions/components/plan-card.tsx` shows backend plan data, default network `BSC`, installments, and a `Subscribe` button.
- Payment verification uses `backend/app/infrastructure/bsc/verifier.py` with configured BSC RPC, USDT contract, receiving address, confirmations, and client-submitted transaction hash.
- Settings in `backend/app/core/config.py` include `bsc_rpc_url`, `bsc_usdt_contract`, `bsc_receiving_address`, and `bsc_confirmations`.
- Public pages must not expose wallet or network details unless explicitly approved.

### Binance connection

- Authenticated exchange pages and credential forms exist under `frontend/src/features/exchanges`.
- `credential-form.tsx` saves API key/secret, hides stored secrets, and supports removal.
- Backend exchange routes and encrypted credential handling already exist.
- The public site should explain the Binance connection requirement but must not change or duplicate the authenticated credential flow.

### Backend and infrastructure constraints

- `backend/app/main.py` registers all routers, health, metrics, CORS, and exception handlers.
- CORS is hard-coded to `http://localhost:3000` in `backend/app/main.py`; production domain CORS is not configured.
- Health endpoint reports `trading_configured` based on CoinMarketCap, Binance, and JWT settings.
- Temporal workflow/client/worker, trading logic, Binance integration, and DB schemas exist and must remain unchanged.
- `README.md` documents startup and checks. Earlier verification passed backend Ruff, mypy, pytest, frontend lint/typecheck/build, and Compose config.

### What already works

- Authenticated workspace routes and data flows.
- Supabase login and session synchronization.
- API bearer-token validation and consistent response envelopes.
- Exchange account and credential management.
- Subscription plan/payment/subscription APIs.
- Automated trading backend, Temporal workflows, and monitoring stack.
- Reusable Button, Card, Input, Badge, Table, Skeleton, and state components.

### What is incomplete or missing

- No public homepage; `/` redirects to `/dashboard`.
- No About, Pricing, Contact, or Sign Up pages.
- No public header/footer or marketing layout.
- No 7T wordmark or public visual identity.
- No legal pages or approved legal copy.
- No forgot-password UI; password recovery behavior is not documented.
- No contact backend or contact form.
- Subscription plans are not seeded by migration.
- No public-domain CORS configuration.
- No frontend test framework.

### Conflicts with requested design

- Public brand `7T` conflicts with current `Crypto V2` labels and metadata.
- Requested blue/cyan palette conflicts with current green primary token.
- Requested public `/` homepage conflicts with current redirect to `/dashboard`.
- Requested public pages conflict with root `AppShell`, which shows the dashboard shell outside `/login`.
- Requested `/signup` does not exist and would need a new Supabase client-side flow.
- Requested forgot-password feature has no existing implementation.
- Requested contact form is conditional and current backend does not support it.
- Requested static pricing content conflicts with backend plans being unseeded and payment UI showing BSC/network details.
- Requested legal footer links have no supplied content or targets.

### What can be reused

- Existing Next.js App Router and TypeScript conventions.
- Existing Tailwind tokens and `cn` utility.
- Existing `Button`, `Card`, `Input`, `Badge`, `Table`, `Skeleton`, `StatusBadge`, and `DataState` components.
- Existing Supabase login flow and provider/session sync.
- Existing API client envelope handling.
- Existing risk/security concepts already present in authenticated exchange and subscription flows.
- Existing authentication and workspace routes without redesign.

### What needs to be designed

- Public route structure that preserves authenticated URLs.
- Public header, footer, wordmark, and shared marketing sections.
- All homepage sections from `Landpage.md`.
- About, Pricing, Contact, login restyle, and signup pages.
- Static dashboard preview with no fabricated data.
- Responsive behavior for public pages.
- Legal/risk page strategy pending approved copy.

### What requires product decisions

- Signup and email verification details.
- Forgot-password behavior and redirect URLs.
- Pricing source of truth and whether public cards are static or API-driven.
- Payment instructions and whether any payment functionality is in scope.
- Legal page copy and destinations.
- Production domain and CORS/API URL.
- Whether authenticated workspace labels should also change from `Crypto V2` to `7T`.

## 16. Existing Functionality to Preserve

Do not break or unnecessarily redesign:

- Supabase login and session persistence.
- `AuthSync` and `RoleSync` in `frontend/src/app/providers.tsx`.
- Bearer-token handling in `frontend/src/lib/api.ts`.
- Current `/dashboard`, `/trading`, `/automation`, `/exchanges`, `/subscriptions`, `/notifications`, `/users`, and `/admin` functionality.
- Authenticated exchange account and API credential flows.
- Subscription creation, payment verification, invoices, refunds, and role-based admin endpoints.
- Backend API contracts and response envelopes.
- Database schemas and migrations.
- Trading strategy logic and Temporal workflows.
- Binance and CoinMarketCap integrations.
- BSC/USDT verification implementation.
- Monitoring, logging, metrics, and Sentry integration.
- Existing component primitives and utility helpers.

Do not install unnecessary packages. Do not introduce a duplicate component system.

## 17. Gaps Between Current Implementation and Requested Design

| Area | Requested | Current | Gap / decision |
| --- | --- | --- | --- |
| Brand | Always `7T`, premium blue/cyan | `Crypto V2`, green primary | Update public identity; decide whether workspace also changes |
| Homepage | Full conversion homepage | Redirect to `/dashboard` | Add public homepage without breaking dashboard URL |
| Layout | Public header/footer | Dashboard shell on all routes except `/login` | Split public and authenticated layouts |
| Navigation | Home, How It Works, Pricing, About, Contact, Login, Get Started | Dashboard sidebar | New public nav and mobile menu |
| About | Company and founder page | Missing | Add page using supplied factual copy |
| Founder visual | Neutral placeholder only | No assets | Create CSS/SVG placeholder, no fake portrait |
| Pricing | 10/20/30-day cards with exact prices | Authenticated plan cards depend on DB plans | Add static approved public cards; decide dynamic source later |
| Payment data | Do not invent wallet/network/procedure | BSC/USDT verification exists in backend/UI | Keep public pages free of payment details unless approved |
| Contact | Contact links; form only if supported | No contact page or backend | Add links only; form blocked pending backend decision |
| Login | Show/hide password, forgot password, validation, auth errors | Basic login exists | Add visibility toggle and approved recovery flow |
| Sign Up | Email/password registration | Missing | Add Supabase signup flow when approved |
| Legal | Terms, Privacy, Risk Disclosure | Missing | Need approved copy and route/link targets |
| CORS | Public production website | Hard-coded localhost origin | Need production domain before API-dependent public features |
| Tests | Reliable verification | No frontend tests | Use lint/typecheck/build plus manual page checks unless tests are approved |

## 18. Implementation Plan for the Later Approved Phase

Implementation begins only after explicit approval of this document.

Recommended order:

1. **Foundation**
   - Introduce a public marketing layout that preserves every existing authenticated URL.
   - Keep `/login` outside the dashboard shell.
   - Add public header/footer, 7T wordmark, and shared section components.
   - Update public metadata to 7T.
   - Adjust Tailwind/CSS token values for the blue/cyan dark palette without changing component APIs.

2. **Homepage**
   - Replace `/` redirect with homepage sections in the exact order from `Landpage.md`.
   - Add static `HeroPreview` with no fabricated performance data.
   - Add anchors for `#how-it-works`.
   - Add CTAs to `/signup`, `/login`, and `/pricing`.

3. **About and Pricing**
   - Add `/about` with founder copy and neutral visual.
   - Add `/pricing` with static approved plan data and shared risk disclaimer.
   - Keep pricing cards consistent with homepage.

4. **Contact**
   - Add `/contact` with the supplied founder, WhatsApp, and email details.
   - Do not add a form unless backend support is separately approved.

5. **Authentication pages**
   - Restyle `/login` with Supabase-compatible email/password form, password toggle, validation, loading/error states, and Sign Up link.
   - Add `/signup` with approved Supabase registration behavior.
   - Add forgot-password behavior only after recovery flow and redirect URLs are confirmed.

6. **Legal and risk pages**
   - Add Terms of Service, Privacy Policy, and Risk Disclosure pages or links only after approved copy/targets exist.
   - Ensure the risk disclaimer is present on homepage, pricing, and footer.

7. **Verification**
   - Run `npm run lint`, `npm run typecheck`, and `npm run build`.
   - Manually verify `/`, `/about`, `/pricing`, `/contact`, `/login`, `/signup`, and all authenticated routes.
   - Check responsive behavior at 375px, 768px, 1024px, and 1440px.
   - Check keyboard navigation, focus states, form states, active navigation states, and reduced-motion behavior.
   - Re-run backend checks if any backend file is touched; preferred plan is no backend changes for the public site.
   - Confirm existing dashboard flows still work after layout changes.

## 19. Open Questions and Decisions Requiring Founder Approval

1. Is the public homepage CTA target `/signup`, or should it point to `/login` until signup is approved?
2. Should Phase 2 implement Supabase `signUp`, and what is the email confirmation redirect URL?
3. Should forgot-password use Supabase recovery, and what should the recovery redirect URL be?
4. Should the authenticated workspace also rename all visible `Crypto V2` labels to `7T`?
5. What production domain should be allowed in backend CORS, and what `NEXT_PUBLIC_API_URL` should public pages use if they call the API?
6. Should public pricing be static copy from `Landpage.md`, or should backend plans be seeded and fetched publicly?
7. Should any payment instructions be exposed publicly, and if so, what wallet address, network, and verification procedure are approved? Current backend uses BSC/USDT verification, but `Landpage.md` forbids inventing these details.
8. What copy and destination should Terms of Service, Privacy Policy, and Risk Disclosure use?
9. Is a contact form approved, or should `/contact` ship with WhatsApp and email links only?
10. Is the neutral founder placeholder acceptable?
11. Should any custom font be added, or is the existing system sans-serif stack acceptable?
12. What is the final production deployment target and build process?

## Appendix — Requirement Coverage Checklist

| Requirement area | Covered in this document |
| --- | --- |
| Project understanding | Section 1 |
| Product explanation | Section 2 |
| Website goals | Section 3 |
| Sitemap | Section 4 |
| Navigation design | Section 5 |
| Homepage section-by-section design | Section 6 |
| About page design | Section 7 |
| Pricing page design | Section 8 |
| Contact page design | Section 9 |
| Login page design | Section 10 |
| Sign Up page design | Section 11 |
| Visual design system | Section 12 |
| Responsive design strategy | Section 13 |
| Reusable component plan | Section 14 |
| Existing implementation audit | Section 15 |
| Existing functionality to preserve | Section 16 |
| Gaps between current implementation and requested design | Section 17 |
| Later implementation plan | Section 18 |
| Open questions and decisions | Section 19 |
| Brand and product truth | Sections 1, 2, 6 |
| Binance connection vs automatic configuration | Sections 2, 6, 8, 17 |
| Pricing consistency | Sections 6, 8, 17 |
| Trust, security, and risk disclaimer | Sections 2, 6, 8, 18 |
| Preservation rules | Sections 4, 15, 16, 18 |
