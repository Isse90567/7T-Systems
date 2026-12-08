# 7T Core Services

Centralized services extracted from Spot Automation (existing implementation, refactored).

## Modules
- **Authentication**: Supabase JWT validation + current-user/eligibility APIs (`/api/v2/authorization/*`).
- **User Management**: profiles, accounts, preferences, admin user/role management (`/api/v2/users/*`, `/api/v2/admin/*`).
- **Subscription Management**: plans, subscriptions, payments, invoices (`/api/v2/subscriptions/*`).

## Database (no third DB)
Uses the existing **`Spot_Automation` Neon database** (owner of these tables). No new database created.
Set `DATABASE_URL`/`DATABASE_DIRECT_URL` to the Spot Automation Neon DB.

## Auth
Preserves existing Supabase Auth integration. Same Supabase project/JWKS/JWT secret and same `user_id` (`sub`) across products.

## Run
```bash
cp .env.example .env  # fill values
docker compose up -d --build
```
Health: `GET /health`

## Notes
- Product-specific trading eligibility checks (exchange connection/balance) remain in Spot Automation; core eligibility covers identity/role/subscription.
- DEX/Spot integrate via HTTP (`CORE_SERVICES_URL`).
