# 7T Authentication & User Profile Integration — Design Document

**Company:** 7T — Somalia Tech  
**Service:** Authentication & User Profile Integration  
**Status:** Design — Pending Final Approval  
**Identity Provider:** Supabase Auth  
**Architecture:** Shared Central Authentication  
**Primary Frontend:** 7T Central Frontend

---

# 1. Purpose

The purpose of this project is to upgrade and centralize the existing Supabase Authentication implementation and integrate it with the 7T Central Frontend.

7T already has a working Supabase Authentication implementation inside the Spot Automation project.

However, the existing implementation is limited mainly to:

- Signup using Email and Password.
- Login using Email and Password.

The goal is NOT to build a new authentication system from scratch.

The goal is to:

1. Audit the existing implementation.
2. Preserve existing working Supabase Auth functionality.
3. Expand and update the existing implementation.
4. Integrate additional Supabase Auth capabilities.
5. Move the central authentication experience to 7T Central Frontend.
6. Integrate all 7T products with one shared Supabase identity.
7. Use Supabase User Metadata for basic user profile management.

---

# 2. Existing Implementation — Important

Supabase Auth is already implemented in Spot Automation.

The existing implementation includes:

- Supabase Auth integration.
- Email and Password Signup.
- Email and Password Login.
- Existing authentication frontend components.
- Existing authentication-related backend integration, where implemented.

This existing implementation must be inspected before any modification.

**OpenCode must NOT assume that authentication is missing or create a replacement implementation from scratch.**

Instead, OpenCode must:

- Identify existing authentication files and modules.
- Understand the current implementation.
- Identify reusable components and services.
- Identify missing capabilities.
- Identify outdated or duplicated code.
- Update and extend the existing implementation.
- Preserve existing working functionality.

Existing Signup and Login must continue working after the refactoring.

---

# 3. Shared Identity Architecture

7T uses ONE shared Supabase Auth Project across all its products.

Products currently include:

- 7T Central Frontend
- Spot Automation
- DEX Trading

Future 7T products must be able to integrate with the same identity system.

Every user must have one unique Supabase `user_id` (UUID).

Example:

```text
7T Account
  user_id: UUID-123

  ├── 7T Central Frontend
  ├── Spot Automation
  ├── DEX Trading
  └── Future 7T Products
```

The same Supabase UUID must identify the same user in every product.

No product should independently create another identity for an existing 7T user.

---

# 4. Authentication Responsibilities

Supabase Auth remains responsible for the actual authentication functionality.

The existing implementation must be expanded to support and correctly integrate the following capabilities.

## 4.1 Signup

Existing capability:

- Email and Password Signup.

Required work:

- Audit the existing Signup implementation.
- Preserve and improve it.
- Ensure correct Supabase user creation.
- Integrate email verification where required.
- Integrate the user profile completion process.
- Ensure successful Signup creates one shared 7T identity.

Do not recreate Signup if the existing implementation can be updated and reused.

## 4.2 Login

Existing capability:

- Email and Password Login.

Required work:

- Audit the existing Login implementation.
- Preserve and improve it.
- Ensure correct session creation.
- Ensure the same identity is recognized across all products.
- Integrate secure session handling with the Central Frontend.

## 4.3 Additional Authentication Capabilities

Inspect and integrate the Supabase-supported capabilities required by 7T:

- Email Verification.
- Phone Authentication.
- Phone Verification.
- Password Reset.
- Password Update.
- Session Management.
- Access Token Management.
- Refresh Token Management.
- Logout.
- Authentication State Management.

These capabilities must be integrated using Supabase's existing SDK and supported APIs.

Do not implement custom equivalents when Supabase already provides the functionality.

---

# 5. User Profile Management — Supabase Responsibility

**IMPORTANT: 7T does NOT need to build a separate User Profile Management system or profile database from scratch.**

Supabase Auth already provides User Metadata functionality.

7T will use Supabase `user_metadata` as the primary storage and management mechanism for basic user profile information.

Supabase is responsible for:

- Storing user profile metadata.
- Retrieving user profile metadata.
- Updating user profile metadata.
- Returning user metadata through the authenticated user object.

The 7T frontend will provide the interface through which users view, complete and update their profiles.

The frontend can use the Supabase SDK to retrieve and update the user's metadata.

## 5.1 Required User Metadata

The following fields will be used:

| Field | Requirement |
|---|---|
| `full_name` | Required |
| `display_name` | Required |
| `avatar_url` | Optional |
| `language` | Required |
| `timezone` | Required |
| `country` | Required |
| `region` | Required |

## 5.2 Metadata Management

The intended behavior:

- During Signup, create the Supabase identity.
- After Signup and any required verification, check whether required profile fields are completed.
- If required fields are missing, direct the user to the profile completion interface.
- Store the profile information in Supabase `user_metadata`.
- Allow the user to view and update their profile through the Central Frontend.
- Other products can retrieve the same profile metadata from the shared Supabase identity.

The implementation must use Supabase-supported methods, such as:

- `auth.getUser()` to retrieve the authenticated user.
- `auth.updateUser({ data: ... })` to update user metadata.

The exact integration must be verified against the existing Supabase SDK version and project configuration.

## 5.3 No Duplicate Profile Storage

Do NOT create:

- A separate central profile database.
- A duplicate user profile table just to store the metadata above.
- A custom profile storage service that duplicates Supabase functionality.
- Separate profile records in Spot Automation and DEX Trading without a specific product requirement.

The basic profile data listed in this document belongs in Supabase `user_metadata`.

Product-specific user data remains in each product's own database.

## 5.4 Metadata Security

Supabase provides two important metadata categories:

**`user_metadata`**

- Used for ordinary user profile information.
- Can be updated by the authenticated user.
- Must not contain trusted security or authorization information.

**`app_metadata`**

- Managed through trusted server-side operations.
- Suitable for trusted application-level attributes.
- Must not be exposed to user-controlled updates.

Do not put roles, permissions, global suspension status or other security-critical values in user-editable `user_metadata`.

---

# 6. Authentication and Central Account Management Separation

Authentication and Central Account Management are different responsibilities.

## Authentication

Supabase Auth is responsible for:

- Identity creation.
- Credentials.
- Signup and Login.
- Verification.
- Password operations.
- Sessions.
- Tokens.
- Authentication state.

## Central Account Management

7T Central Account Management is responsible for company-level account lifecycle and status, including:

- Global account status.
- Global suspension and reactivation.
- Product-specific suspension.
- Account deletion requests.
- Account lifecycle events.
- Audit history.

These responsibilities must not be confused with basic Supabase User Metadata.

The Central Account Management implementation will be designed separately.

No third Neon database should be created for this purpose.

---

# 7. Frontend Architecture

## 7.1 7T Central Frontend

7T Central Frontend becomes the primary entry point for all 7T users.

It will contain:

- Signup.
- Login.
- Email and Phone Verification.
- Password Reset.
- Profile Completion.
- Profile Management.
- Central Account Portal.
- Product Directory.
- Product Access.
- Account Settings.

Authentication and basic profile management must no longer depend on the Spot Automation Frontend.

## 7.2 Spot Automation Frontend

Spot Automation retains its independent product frontend.

Its existing authentication implementation must be audited and refactored.

Central authentication UI and duplicated profile management must be removed from its product-specific responsibilities after the Central Frontend integration has been verified.

Spot Automation must continue using the shared Supabase identity.

Its product-specific settings and trading-related user data must remain in its own database.

## 7.3 DEX Trading Frontend

DEX Trading retains its independent product frontend.

It must integrate with the same Supabase Auth Project and recognize the same user UUID.

It must not create an independent user identity or duplicate central profile management.

---

# 8. Backend Authentication Integration

Both product backends must securely validate Supabase-issued access tokens.

Required behavior:

- Verify JWT signatures.
- Validate issuer.
- Validate expiration.
- Validate audience where applicable.
- Extract the authenticated Supabase user UUID.
- Use the verified UUID as the user's identity.
- Never trust a user ID supplied only by frontend request parameters.

The existing JWT verification implementation must be audited and reused where appropriate.

Do not remove necessary backend token verification during frontend refactoring.

Supabase service-role and secret keys must remain server-side.

---

# 9. Shared Identity and Existing User Data Migration

Spot Automation and DEX Trading must use the same Supabase user UUID.

However, their existing databases may contain product-specific user records or previously generated user IDs.

Before changing anything, OpenCode must audit:

- Existing user IDs in Spot Automation.
- Existing user IDs in DEX Trading.
- Related foreign keys.
- User-owned records.
- Authentication-to-database mappings.
- Subscription and trading records.
- Existing database constraints.

If existing product records use IDs different from the shared Supabase UUID, prepare a safe migration plan.

The migration must:

1. Map existing user records to their correct Supabase UUID.
2. Preserve existing business data.
3. Update dependent foreign keys safely.
4. Verify ownership and record relationships.
5. Prevent users from accessing another user's data.
6. Verify the migration before removing old mappings.

Do not delete existing records or change IDs blindly.

Each product must continue storing its own business-specific user data.

---

# 10. Session Integration Across Products

7T Central Frontend is the primary authentication entry point.

When a user selects a product:

1. Central Frontend identifies the selected product.
2. The product access flow establishes an authenticated session using the shared Supabase Auth integration.
3. The product backend verifies the Supabase access token.
4. The product identifies the user through the shared UUID.
5. The product checks its own subscription and access requirements.
6. The user enters the product if access is permitted.

Session integration must be designed securely.

Do not pass access tokens or refresh tokens through URL query parameters.

Do not assume that two independent frontend applications automatically share browser sessions. Verify the actual Supabase client, domain, cookie and token configuration before implementation.

---

# 11. Existing Implementation Update Requirements

This project is an UPDATE, REFACTORING AND INTEGRATION of existing functionality.

It is NOT a greenfield authentication project.

OpenCode must follow these rules:

1. Inspect the existing Spot Automation implementation before editing.
2. Identify which Supabase Auth features already work.
3. Identify which features are missing.
4. Reuse existing working code where appropriate.
5. Extend Signup and Login instead of rebuilding them unnecessarily.
6. Integrate the additional Supabase capabilities.
7. Use Supabase `user_metadata` for basic user profile management.
8. Remove duplicated profile responsibilities from product frontends.
9. Integrate the Central Frontend.
10. Integrate Spot Automation and DEX Trading with the shared identity.
11. Preserve existing user records and product functionality.
12. Verify all changes against this Design Document.

Do not delete existing modules until their replacement or new integration has been implemented and verified.

---

# 12. Out of Scope

The following are not part of this Authentication and User Profile Integration design:

- Building a custom authentication provider.
- Building a custom password management system.
- Creating a separate central profile database.
- Rebuilding Supabase User Metadata functionality.
- Creating a third Neon database.
- Building product-specific user identities.
- Building a separate Admin Dashboard.
- Implementing subscription business logic.
- Implementing the complete Central Account Management service.

These must remain separate responsibilities.

---

# 13. Expected Final Result

After implementation:

- 7T has one shared Supabase Auth identity system.
- Existing Email and Password Signup/Login continue working.
- Additional required Supabase Auth capabilities are integrated.
- Basic user profile management uses Supabase `user_metadata`.
- No duplicate central profile database is created.
- 7T Central Frontend becomes the primary authentication and account entry point.
- Spot Automation and DEX Trading use the same Supabase user UUID.
- Each product retains its independent business data.
- Authentication is no longer dependent on Spot Automation's frontend.
- Future 7T products can integrate with the same identity system.

---

# Core Design Principle

**Do Not Rebuild What Supabase Already Provides.**

**Extend the Existing Implementation.**

**One 7T Account — One Shared Identity — Multiple Independent Products.**



# 7T Central Frontend & Core Services
## Design Specification — V1

**Company:** 7T — Somalia Tech  
**Document Type:** Design Specification  
**Status:** Design Agreement  
**Scope:** Central Frontend, 7T Core Database, API Endpoints and Product Integrations

---

# 1. Project Overview

7T Central Frontend waa xarunta dhexe ee ay users-ku ka maamulayaan xiriirkooda dhammaan Products-ka 7T.

Waxay u adeegaysaa laba ujeeddo:

1. Public Website: In dadka ay ka bartaan 7T iyo Products-keeda, kadibna ay samaystaan account ama login sameeyaan.
2. Authenticated User Portal: In users-ku hal meel ka arkaan Products-ka, maamulaan Profile-kooda, arkaan Subscriptions-kooda, kana iibsadaan Subscriptions-ka Products-ka 7T.

7T Core Services waxay noqonayaan adeegyada dhexe ee maamula Product Catalog, Payments iyo Subscriptions.

## 1.1 Main Objectives

- In la helo hal Central Frontend oo ay wada isticmaalaan dhammaan Products-ka 7T.
- In user-ku hal account ku isticmaali karo Products-ka kala duwan.
- In dhammaan Products-ka 7T lagu soo bandhigo hal meel.
- In Subscriptions-ka dhammaan Products-ka laga iibsado Central Frontend-ka.
- In Payment iyo Subscription Management laga maamulo 7T Core Services.
- In Spot Automation iyo DEX Trading ay ka madax-bannaanaadaan Subscription Management-kooda gudaha.
- In architecture-ku taageeri karo Products cusub oo 7T mustaqbalka ku darto.

---

# 2. System Architecture

System-ku wuxuu ka koobnaanayaa:

1. 7T Central Frontend
2. 7T Core Backend / API
3. 7T Core Database
4. Supabase Authentication
5. Spot Automation
6. DEX Trading

## 2.1 High-Level Architecture

```text
                  7T CENTRAL FRONTEND
                          |
                          |
                    7T CORE API
                          |
             +------------+------------+
             |            |            |
             |            |            |
        PRODUCT       PAYMENT      SUBSCRIPTION
        CATALOG       SERVICE        SERVICE
             |            |            |
             +------------+------------+
                          |
                   7T CORE DATABASE
                          |
             +------------+------------+
             |                         |
             |                         |
       SPOT AUTOMATION             DEX TRADING
       Own Database                Own Database
       Own Business Logic          Own Business Logic


                  SUPABASE AUTH
                       |
             Shared User Identity
                       |
             Central Frontend
                       |
             Spot Automation & DEX
```

## 2.2 Database Architecture

7T Core wuxuu yeelanayaa Database u gaar ah, sida Spot Automation iyo DEX Trading.

Database-ka 7T Core wuxuu ka koobnaanayaa saddex Table oo keliya:

1. Product Catalog
2. Payment
3. Subscription

Ma samaynayno Database afraad ama Table kale oo aan heshiis laga gaarin.

Spot Automation iyo DEX Trading waxay sii haysanayaan Database-yadooda iyo business logic-kooda kale.

---

# 3. Central Frontend Structure

Central Frontend-ku wuxuu yeelanayaa laba qaybood oo kala duwan:

1. Public Website
2. Authenticated User Portal

Labada qaybood waxay yeelanayaan bogag iyo navigation u gaar ah.

---

# 4. Public Website

Public Website-ka waxaa isticmaali kara dadka aan weli Login samayn.

## 4.1 Home / Marketing Page

Waa bogga ugu horreeya ee qofku arko marka uu booqdo website-ka 7T.

Waxa uu ka koobnaanayaa:

- Hero Section
- Introduction to 7T
- Products Overview
- Company Vision
- Why 7T
- Call to Action
- Footer

Ujeeddadu waa in qofku si kooban u fahmo waxa 7T tahay iyo adeegyada ay bixiso.

## 4.2 Products Page

Boggan wuxuu soo bandhigayaa dhammaan Products-ka 7T.

Product kasta wuxuu yeelanayaa xogtiisa aasaasiga ah:

- Product Name
- Description
- Logo / Image
- Availability Status
- Product Details
- Relevant Action

Products cusub waa lagu dari karaa Product Catalog-ka 7T Core.

## 4.3 About 7T

Boggan wuxuu ka koobnaanayaa:

- About the Company
- Our Mission
- Our Vision
- Our Direction
- Founder / Developer Information
- Founder Photo
- Company Introduction

Founder/Developer information-ka iyo sawirka waxaa lagu dari doonaa xog rasmi ah oo la ansixiyey.

## 4.4 Social Media

Boggan wuxuu soo bandhigayaa links-ka rasmiga ah ee 7T social media accounts.

Tusaalooyin:

- LinkedIn
- X
- Facebook
- Instagram
- YouTube
- TikTok

Kaliya accounts-ka 7T ee rasmiga ah ayaa la gelinayaa.

## 4.5 Signup / Login

Supabase Auth ayaa maamulaya Authentication-ka.

Signup iyo Login-ka Email/Password horay ayay uga jiraan Spot Automation. Implementation-kaas waa in la audit-gareeyo, la ilaaliyo, lana update-gareeyo ama la ballaariyo.

Dib loogama dhisayo Authentication cusub oo Supabase beddelaya.

---

# 5. Authenticated User Portal

Marka user-ku Signup ama Login sameeyo, wuxuu imanayaa Central User Portal-ka.

Portal-ku wuxuu yeelanayaa lix qaybood oo waaweyn:

1. Dashboard
2. My Products
3. My Profile
4. Subscriptions
5. Settings
6. Help & Support

About 7T iyo Social Media sidoo kale waxaa laga heli karaa meelaha ku habboon ee portal-ka, sida Footer-ka.

## 5.1 Dashboard

Dashboard-ku wuxuu user-ka siinayaa overview kooban oo account-kiisa iyo Products-kiisa ah.

Waxyaabaha lagu soo bandhigayo:

- Welcome Message
- Number of Active Products
- Active Subscriptions
- Subscription Expiration Information
- Other Available Products
- Recent Activity / Purchases

Xogta Dashboard-ka waxaa laga soo ururinayaa 7T Core API iyo Supabase halka ay khusayso.

## 5.2 My Products

Boggan wuxuu soo bandhigayaa dhammaan Products-ka 7T.

Muhiim:

User-ku wuxuu arki karaa dhammaan Products-ka, xitaa haddii uusan Active Subscription ku lahayn.

Product kasta wuxuu yeelanayaa xaalad cad:

- Active: User-ku wuxuu leeyahay Subscription shaqaynaya.
- Not Subscribed: User-ku weli ma iibsan Subscription.
- Expired: Subscription-kii hore wuu dhammaaday.

Product kasta wuxuu yeelanayaa action ku habboon xaaladdiisa, sida:

- Open Product
- Buy Subscription
- Renew Subscription

## 5.3 My Profile

Profile-ka user-ka waxaa maamulaya Supabase Auth `user_metadata`.

Fields-ka Profile-ka:

| Field | Requirement |
|---|---|
| full_name | Required |
| display_name | Required |
| avatar_url | Optional |
| language | Required |
| timezone | Required |
| country | Required |
| region | Required |

7T uma samaynayso User Profile Database gaar ah.

Frontend-ku wuxuu adeegsanayaa Supabase SDK si uu u akhriyo una cusboonaysiiyo xogta user-ka.

Xogaha amniga iyo permissions-ka laguma kaydinayo user-editable `user_metadata`.

## 5.4 Subscriptions

Boggan wuxuu user-ka tusayaa dhammaan Subscriptions-kiisa.

Waxyaabaha la soo bandhigayo:

- Product Name
- Subscription Status
- Subscription Plan
- Start Date
- Expiration Date
- Subscription History

User-ku wuxuu ka arki karaa Subscriptions-kiisa Products-ka kala duwan hal meel.

Subscription Management-ku wuxuu hoos imanayaa 7T Core Services.

## 5.5 Settings

Settings-ku wuxuu ka koobnaanayaa:

- Language Preferences
- Timezone Preferences
- Account Preferences
- Logout

Profile preferences-ka waxaa lala jaanqaadinayaa Supabase `user_metadata` halka ay khusayso.

## 5.6 Help & Support

Help & Support wuxuu ka koobnaanayaa:

- FAQ
- Help Information
- Contact Support
- Direct WhatsApp Contact

WhatsApp-ku wuxuu noqonayaa habka tooska ah ee user-ku kula soo xiriirayo 7T.

User-ku wuxuu taabanayaa WhatsApp link, kadibna wuxuu si toos ah u bilaabi karaa wada sheekaysiga ama wicitaanka.

WhatsApp Number-ka rasmiga ah waxaa lagu dari doonaa Static Configuration.

Hadda ma dhisayno Support Ticket System ama Support Database.

---

# 6. Central Subscription Marketplace

Central Frontend-ku wuxuu noqonayaa meesha dhexe ee user-ku ka iibsan karo Subscriptions-ka dhammaan Products-ka 7T.

User-ku wuxuu awoodi doonaa:

- Inuu arko dhammaan Products-ka.
- Inuu doorto Product.
- Inuu arko Subscription options-ka Product-ka.
- Inuu bilaabo Payment.
- Inuu arko Payment status.
- Inuu arko Subscription status.
- Inuu cusboonaysiiyo Subscription marka loo baahdo.

Subscription Service cusub lagama dhisayo Spot Automation iyo DEX Trading gudahooda.

7T Core Services ayaa noqonaya milkiilaha dhexe ee Subscription Management.

---

# 7. Authentication & User Identity

## 7.1 Identity Provider

Supabase Auth ayaa ah Identity Provider-ka 7T.

Signup/Login-ka hadda jira ee Spot Automation waa in dib loo eego oo laga faa'iidaysto.

Hawlaha la doonayo in Supabase laga faa'iidaysto waxaa ka mid ah:

- Email/Password Signup
- Login
- Email Verification
- Phone Authentication
- Password Reset
- Password Update
- Session Management
- Token Management
- Logout

Capabilities-ka aan weli implementation-kooda jirin waxaa lagu daraa iyadoo la adeegsanayo Supabase SDK/APIs, halkii dib looga dhisi lahaa.

## 7.2 Shared User Identity

Spot Automation iyo DEX Trading waxay isticmaali doonaan isla Supabase Auth Project iyo isla user identity.

`user_id`-ga Supabase UUID ayaa noqonaya aqoonsiga dhexe ee user-ka.

7T Core, Spot Automation iyo DEX Trading waa inay si sax ah u isticmaalaan aqoonsigaas.

## 7.3 JWT Verification

Backend-yadu waa inay xaqiijiyaan Supabase JWT.

- Backend-ku waa inuu ka soo saaraa user ID-ga token la xaqiijiyey.
- User ID-ga Frontend-ka soo diro kaligiis lama aamini karo.
- User-ku wuxuu heli karaa oo keliya xogtiisa.
- Supabase secret/service-role keys laguma soo bandhigayo Frontend-ka.

## 7.4 Session Integration

Central Frontend iyo Product Frontends waa inay isticmaalaan isla user identity.

Session/token handoff-ka u dhexeeya domains-ka waa in si ammaan ah loo naqshadeeyaa.

JWT laguma gudbinayo URL query parameters.

Lama malaynayo in browser session-ka si automatic ah uga wada shaqaynayo domains kala duwan; habka session integration-ka waa in la xaqiijiyaa.

---

# 8. 7T Core Database Design

7T Core Database wuxuu ka koobnaanayaa saddex Table.

## 8.1 Product Catalog

Ujeeddo:

In lagu kaydiyo xogta aasaasiga ah ee dhammaan Products-ka 7T.

Xogta Product Catalog-ka waxaa adeegsanaya:

- Central Frontend
- Subscription Service
- Payment Service
- Product Integrations

Product kasta wuxuu yeelanayaa aqoonsi rasmi ah oo Products-ka kale iyo adeegyada 7T Core ay tixraaci karaan.

Product Catalog-ku wuxuu noqonayaa source of truth-ka xogta guud ee Products-ka.

## 8.2 Payment

Ujeeddo:

In lagu kaydiyo Payment records-ka user-yada ee dhammaan Products-ka 7T.

Payment Service-ku wuxuu masuul ka noqonayaa:

- Payment Initiation
- Payment Status
- Payment Verification
- Transaction Reference
- Payment Provider Integration
- Webhook Processing

Payment records-ka waxaa lala xiriirinayaa user-ka iyo Product-ka ay khuseeyaan.

## 8.3 Subscription

Ujeeddo:

In lagu kaydiyo Subscriptions-ka user-yada ee dhammaan Products-ka 7T.

Subscription Service-ku wuxuu masuul ka noqonayaa:

- Subscription Creation
- Subscription Activation
- Subscription Status
- Subscription Start Date
- Subscription Expiration
- Subscription History
- Subscription Renewal

Subscription kasta waa inuu la xiriiraa user-ka iyo Product-ka uu khuseeyo.

## 8.4 Database Ownership

| Data | Owner |
|---|---|
| Product Catalog | 7T Core |
| Payment Records | 7T Core |
| Subscription Records | 7T Core |
| User Identity | Supabase Auth |
| User Profile | Supabase user_metadata |
| Spot Automation Business Data | Spot Automation Database |
| DEX Trading Business Data | DEX Trading Database |
| Company Information | Static Configuration |

Ma samaynayno User Profile Table, Support Table, ama Company Information Table.

---

# 9. 7T Core API Endpoints

API-ga 7T Core wuxuu yeelanayaa saddex qaybood oo waaweyn, kuwaas oo ku salaysan saddexda Database Tables.

Base path:

`/api/v1`

## 9.1 Product Catalog Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/products` | Soo qaad dhammaan Products-ka |
| GET | `/api/v1/products/{product_id}` | Soo qaad Product gaar ah |
| GET | `/api/v1/products/slug/{slug}` | Soo qaad Product adigoo adeegsanaya slug |

Product Catalog endpoints-ka user-facing API-ga hadda waa Read operations.

CRUD/Admin endpoints laguma darin scope-kan.

## 9.2 Subscription Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/subscriptions` | Soo qaad Subscriptions-ka user-ka |
| GET | `/api/v1/subscriptions/{subscription_id}` | Soo qaad Subscription gaar ah |
| POST | `/api/v1/subscriptions` | Abuur Subscription |
| GET | `/api/v1/subscriptions/product/{product_id}` | Soo qaad Subscription-ka user-ka ee Product gaar ah |

Subscription creation-ku waa inuu ku xiran yahay Payment la xaqiijiyey ama hab kale oo server-ku si rasmi ah u oggolaaday.

User-ku ma abuuri karo Active Subscription isagoo kaliya Frontend-ka ka codsanaya.

## 9.3 Payment Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/payments` | Bilow Payment |
| GET | `/api/v1/payments` | Soo qaad Payments-ka user-ka |
| GET | `/api/v1/payments/{payment_id}` | Soo qaad Payment gaar ah |
| POST | `/api/v1/payments/{payment_id}/verify` | Xaqiiji Payment |
| POST | `/api/v1/payments/webhook/{provider}` | Qaabil Payment Provider Webhook |

Payment API-ga waxaa loo naqshadaynayaa si uu mustaqbalka u taageeri karo Payment Providers kala duwan.

Webhook kasta waa in si ammaan ah loo xaqiijiyaa.

---

# 10. API Request & Response Design Requirements

Endpoints-ka qaarkood waxay u baahan yihiin Request Body, halka qaar kalena ay isticmaalaan URL parameters iyo authenticated user context.

Request iyo Response schemas waa in si rasmi ah loo qeexaa.

## 10.1 Endpoints Requiring Input Design

### Payment Initiation

`POST /api/v1/payments`

Waa in la qeexaa xogta Frontend-ku soo dirayo marka user-ku bilaabayo Payment.

Backend-ku waa inuu xaqiijiyaa Product-ka iyo qiimaha rasmiga ah.

Amount iyo currency uu user-ku soo diro si toos ah looma aamini karo.

### Payment Verification

`POST /api/v1/payments/{payment_id}/verify`

Waa in la qeexaa xogta loo baahan yahay si Payment loo xaqiijiyo.

Verification-ku waa inuu ku salaysnaadaa xogta rasmiga ah ee Payment Provider-ka.

### Payment Webhook

`POST /api/v1/payments/webhook/{provider}`

Waa in la qeexaa Provider-specific payload, signature verification iyo event handling.

### Subscription Creation

`POST /api/v1/subscriptions`

Waa in la qeexaa xogta loo baahan yahay si Subscription loo abuuro.

Subscription-ku waa inuu ku xirmaa Payment la xaqiijiyey.

## 10.2 Endpoints Using URL Parameters / Authenticated Context

GET endpoints-ku badankood uma baahna Request Body.

Waxay isticmaali doonaan:

- Path Parameters
- Optional Query Parameters
- Verified Supabase JWT
- Authenticated User ID

## 10.3 Standard API Design Requirements

Endpoint kasta waa inuu yeeshaa:

- Request Schema
- Response Schema
- Field Validation
- Authentication Requirements
- Authorization Rules
- HTTP Status Codes
- Error Responses
- Logging Requirements

---

# 11. Payment & Subscription Workflow

Habka guud ee iibka iyo Subscription activation-ku wuxuu noqonayaa:

```text
1. User selects a Product
            |
            v
2. User selects a Subscription option
            |
            v
3. Central Frontend sends Payment request
            |
            v
4. 7T Core validates Product and price
            |
            v
5. Payment is initiated
            |
            v
6. Payment Provider processes payment
            |
            v
7. Payment is verified
            |
            v
8. Payment status is updated
            |
            v
9. Subscription is created / activated
            |
            v
10. User can access the Product
```

## 11.1 Payment Security

- Frontend-ku ma go'aamin karo in Payment guulaystay.
- Backend-ku waa inuu xaqiijiyaa Payment Provider response.
- Webhook signature waa in la xaqiijiyaa.
- Duplicate webhook events waa in si ammaan ah loo maareeyaa.
- Hal Payment ma abuuri karo Subscription laba jeer.
- Amount, currency iyo Product waa in lala barbar dhigo xogta rasmiga ah.

## 11.2 Subscription Activation

Subscription lama Active-gareynayo ilaa Payment si sax ah loo xaqiijiyo, marka Payment loo baahan yahay.

Payment iyo Subscription records-ku waa inay yeeshaan xiriir cad.

---

# 12. Integration with Spot Automation & DEX Trading

Spot Automation iyo DEX Trading waa Products madax-bannaan, laakiin waxay isticmaali doonaan 7T Core Services.

## 12.1 Subscription Layer Extraction

Subscription Management-ka hadda ku jira Spot Automation iyo DEX Trading waa in laga saaraa Product-yadaas, kadibna loo wareejiyaa 7T Core.

Hawshani ma aha in wax walba dib looga dhiso eber.

Waa in marka hore la audit-gareeyo implementation-ka jira, kadibna si taxaddar leh loo refactor-gareeyo loona migrate-gareeyo.

## 12.2 Data Migration

- Existing Subscription data waa in la ilaaliyaa.
- Existing user IDs waa in lala jaanqaadiyaa Supabase UUID.
- Existing foreign-key relationships waa in la ilaaliyaa ama si sax ah loo migrate-gareeyaa.
- Lama samaynayo blind deletion.
- Existing business data lama tirtirayo.

## 12.3 Product Access

Spot Automation iyo DEX Trading waa inay xaqiijiyaan in user-ku leeyahay Subscription ku habboon Product-ka uu doonayo inuu isticmaalo.

7T Core ayaa noqonaya source of truth-ka Subscription records-ka.

Habka Product-yadu ula xiriirayaan 7T Core si ay u xaqiijiyaan access-ka waa inuu ahaadaa server-to-server integration ammaan ah.

Frontend-only checks looma isticmaali karo security enforcement.

---

# 13. Static Configuration

Xogaha aan u baahnayn Database waxaa lagu kaydinayaa Static Configuration.

## 13.1 Company Information

Waxyaabaha lagu kaydinayo:

- Company Name
- Company Description
- Mission
- Vision
- Company Direction
- Founder Information
- Founder Photo
- Social Media Links
- WhatsApp Contact Number

Xogtan looma samaynayo Database Table.

## 13.2 WhatsApp

WhatsApp Number-ka rasmiga ah waxaa lagu kaydinayaa configuration.

Help & Support iyo meelaha kale ee Contact Support waxay isticmaali doonaan WhatsApp Direct Link.

---

# 14. Security Requirements

Security-gu waa qayb muhiim ah oo ka mid ah 7T Core iyo Central Frontend.

Shuruudaha aasaasiga ah:

1. Supabase JWT verification.
2. Server-side user identity validation.
3. User data isolation.
4. Payment verification.
5. Secure webhook signature validation.
6. Idempotency for payment processing.
7. No service-role secrets in frontend.
8. Secure server-to-server communication.
9. Product access verification.
10. Input validation iyo error handling.

User-ku waa inuu awood u yeeshaa inuu arko oo keliya Payments iyo Subscriptions-kiisa.

---

# 15. Important Architectural Constraints

Go'aannadan waa in la ilaaliyaa:

- 7T Core wuxuu leeyahay Database u gaar ah.
- 7T Core Database-ku wuxuu ka kooban yahay saddex Table oo keliya: Product Catalog, Payment iyo Subscription.
- User Profile Database cusub lama samaynayo.
- Supabase Auth ayaa ah Identity Provider-ka.
- Company Information waa Static Configuration.
- Support hadda waa WhatsApp Direct Contact iyo Help Information.
- Support Ticket Database hadda lama samaynayo.
- Central Frontend-ku waa meesha dhexe ee Subscription purchases-ka.
- Dhammaan Products-ka 7T waa la tusayaa, xitaa haddii user-ku aanu Active Subscription lahayn.
- Spot Automation iyo DEX Trading waxay sii haystaan Database-yadooda iyo business logic-kooda kale.
- Subscription Management waxaa laga saarayaa Spot Automation iyo DEX Trading, waxaana loo wareejinayaa 7T Core.
- Central Account Management hadda lama dhisayo.
- Database afraad lama samaynayo.
- Ma jiro Admin API Design oo hadda scope-kan ku jira.

---

# 16. Design Scope vs. Implementation

Dokumentigan waa **Design Specification Only**.

Ma aha Implementation Instructions.

Ma amrayo in code la qoro, files la beddelo, database la migrate-gareeyo ama services la deploy-gareeyo.

Ujeeddadiisu waa in uu si cad u qeexo:

- Waxa la dhisayo.
- Sida Central Frontend-ku u shaqaynayo.
- Sida 7T Core loo qaabaynayo.
- Database ownership.
- API Endpoints.
- Authentication iyo integrations.
- Security requirements.
- Architectural constraints.

Waxyaabaha aan weli si buuxda loo qeexin, sida exact database columns, field types, subscription pricing structure, payment provider-specific schemas iyo qaar ka mid ah Request/Response details, waa in loo aqoonsadaa faahfaahinta design-ka ee weli u baahan qeexid iyo ansixin.

---

# 17. Final Architecture Summary

7T Central Frontend wuxuu noqonayaa meesha dhexe ee users-ku ka heli karaan dhammaan Products-ka 7T, ka maamuli karaan Profile-kooda, ka arki karaan Subscriptions-kooda, kana iibsan karaan adeegyada 7T.

7T Core Services wuxuu noqonayaa xarunta dhexe ee:

1. Product Catalog
2. Payment Management
3. Subscription Management

Supabase Auth wuxuu maamulayaa User Identity, halka Spot Automation iyo DEX Trading ay sii ahaanayaan Products madax-bannaan oo isticmaala shared identity iyo 7T Core Subscription Services.

**The architectural goal is to build a centralized 7T user experience and shared core services while keeping each product's business logic and product-specific data independent.**

**End of Design Specification — V1**