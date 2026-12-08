# CRYPTO PROJECT V2 — COMPLETE SYSTEM DESIGN

## 1. Project Overview

### Project Name
Crypto Trading Automation Platform — Version 2

### Project Purpose
Build an automated cryptocurrency spot-trading platform that collects market data, analyzes market conditions, generates trading decisions, and executes approved BUY trades through Binance Spot API.

The system uses deterministic Python trading logic and Temporal for workflow orchestration.

### Core Principles
- Spot trading only.
- No futures or leverage.
- No LLM-based trading decisions.
- Deterministic Python trading logic.
- Temporal manages workflow orchestration.
- Process trading pairs sequentially.
- Keep trading decisions and order execution separate.
- Store trading records and results in PostgreSQL.
- Provide a frontend for monitoring and management.

---

## 2. Technology Stack

### Backend
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy

### Workflow Orchestration
- Temporal
- Temporal Workflows
- Temporal Activities
- Sequential Workflow Processing

### Market Data
- CoinMarketCap API
- OHLCV Market Data

### Order Execution
- Binance Spot API

### Frontend
- TypeScript
- Next.js
- React
- Tailwind CSS
- shadcn/ui
- Zustand
- TanStack Query

### Architecture
- Modular Monolith
- Feature-Based Architecture

---

## 3. Trading Configuration

### Trading Pairs

The system processes these five pairs in a fixed order:

1. BTCUSDT
2. ETHUSDT
3. BNBUSDT
4. SOLUSDT
5. XRPUSDT

### Timeframes

The system uses four timeframes:

- 4H — Main market trend.
- 1H — Support zone and market structure.
- 15M — Bullish reversal confirmation.
- 5M — Entry timing.

### Indicators

- EMA 9
- EMA 21
- RSI 14

Indicators are calculated using OHLCV market data.

### Market Data Requirements

The system collects:

- Open
- High
- Low
- Close
- Volume
- Candle timestamp

Only closed candles should be used for trading analysis.

---

## 4. Frontend Architecture

The frontend contains nine main features.

### 4.1 Authentication
Responsible for:
- User registration
- User login
- Logout
- Password management
- Session management
- Authentication protection

### 4.2 Dashboard
Responsible for:
- Trading overview
- Account summary
- Recent trading activity
- Trading performance
- Important system information

### 4.3 Trading Management
Responsible for:
- Trading decisions
- BUY signals
- NO_TRADE results
- Trade history
- Order execution results
- Trading performance

Both BUY and NO_TRADE decisions must be visible to the user.

### 4.4 Automation Management
Responsible for:
- Starting automation
- Stopping automation
- Automation status
- Trading cycle history
- Monitoring automation execution

The automation cycle runs every 20 minutes.

### 4.5 Exchange Management
Responsible for:
- Binance exchange connection
- API credential management
- Exchange connection status
- Exchange account information

### 4.6 Subscription Management
Responsible for:
- Subscription information
- Current subscription plan
- Subscription status
- Subscription history

### 4.7 Notifications Management
Responsible for:
- Trading notifications
- Automation notifications
- Execution notifications
- System notifications

### 4.8 User Management
Responsible for:
- User profile
- Account information
- User settings
- User account management

### 4.9 Admin Management
Responsible for:
- User administration
- Platform monitoring
- Subscription administration
- System management

### User Roles

**Trader**
- Authentication
- Dashboard
- Trading Management
- Automation Management
- Exchange Management
- Subscription Management
- Notifications Management
- User Management

**Admin**
- Authentication
- Admin Management
- Administrative dashboard and monitoring access

---

## 5. Backend Architecture

The backend follows Modular Monolith + Feature-Based Architecture.

### Main Structure

```text
backend/
│
├── app/
│   │
│   ├── features/
│   │   ├── authentication/
│   │   ├── users/
│   │   ├── trading/
│   │   ├── automation/
│   │   ├── exchanges/
│   │   ├── subscriptions/
│   │   ├── notifications/
│   │   └── admin/
│   │
│   ├── infrastructure/
│   │   ├── temporal/
│   │   ├── coinmarketcap/
│   │   └── binance/
│   │
│   ├── shared/
│   │   ├── database/
│   │   ├── security/
│   │   ├── exceptions/
│   │   └── utilities/
│   │
│   └── main.py
│
├── tests/
├── migrations/
├── requirements.txt
└── README.md
```

### Feature Structure

Each feature can contain:

```text
feature_name/
│
├── routes.py
├── schemas.py
├── models.py
├── services.py
└── repositories.py
```

Additional folders can be introduced when the feature requires them.

### Feature Responsibilities

**Authentication**
- Authentication endpoints
- Login and registration logic
- Session and token management

**Users**
- User profiles
- User information
- User settings

**Trading**
- Trading decisions
- Trading strategy
- Temporal trading workflow
- Trading activities
- Trading records
- Execution results

**Automation**
- Start automation
- Stop automation
- Automation status
- Cycle monitoring
- Automation history

**Exchanges**
- Binance connection
- Exchange credentials
- Exchange account management

**Subscriptions**
- Subscription plans
- Subscription status
- Subscription records

**Notifications**
- Notification creation
- Notification delivery
- Notification history

**Admin**
- Administrative operations
- Platform monitoring
- User administration

### Infrastructure Responsibilities

**Temporal**
- Temporal client
- Temporal Worker setup
- Workflow registration
- Activity registration

**CoinMarketCap**
- Market data API integration

**Binance**
- Spot order execution
- Order status verification
- Exchange account integration

FastAPI and the Temporal Worker may run as separate processes while sharing the same backend codebase.

---

## 6. Temporal Trading Workflow Design

### Main Workflow

The system uses one main Temporal Workflow:

`TradingWorkflow`

This Workflow directly manages all five trading pairs.

There is no separate child Workflow for each trading pair.

### Workflow Responsibilities

The Workflow controls:

- Trading cycle creation
- Trading pair sequence
- Activity execution order
- BUY and NO_TRADE branching
- Pair-level failure handling
- Cycle completion

### Trading Activities

Each trading pair passes through four sequential Activities.

#### Activity 1: Market Data Activity

Responsibility:

- Fetch OHLCV data from CoinMarketCap.
- Retrieve the required timeframes.
- Validate market data.
- Normalize market data.
- Return validated candle data.

#### Activity 2: Market Analysis Activity

Responsibility:

- Calculate EMA 9.
- Calculate EMA 21.
- Calculate RSI 14.
- Identify swing highs and swing lows.
- Analyze market structure.
- Identify support zones and reactions.
- Identify bullish reversal patterns.

#### Activity 3: Trade Decision Activity

Responsibility:

- Evaluate the trading strategy.
- Evaluate market analysis results.
- Generate BUY or NO_TRADE.
- Save the trading decision.
- Return the decision and relevant identifiers.

Both BUY and NO_TRADE decisions must be delivered to the frontend.

The exact separation of decision persistence and frontend delivery remains an implementation decision to finalize.

#### Activity 4: Trade Execution Activity

This Activity runs only when the decision is BUY.

Responsibility:

- Perform final risk checks.
- Calculate order quantity.
- Validate available balance.
- Apply position sizing.
- Submit the order to Binance Spot API.
- Verify order status and fills.
- Save execution results.

---

## 7. Sequential Workflow Execution

The five trading pairs must be processed in this order:

```text
BTCUSDT
   ↓
ETHUSDT
   ↓
BNBUSDT
   ↓
SOLUSDT
   ↓
XRPUSDT
```

Each pair must finish before the next pair begins.

### Pair Processing Flow

```text
Start Pair
    |
    v
Market Data Activity
    |
    v
Market Analysis Activity
    |
    v
Trade Decision Activity
    |
    v
Is Decision BUY?
    |
    ├── YES
    |     |
    |     v
    |  Deliver Decision
    |     |
    |     v
    |  Trade Execution Activity
    |     |
    |     v
    |  Complete Pair
    |
    └── NO_TRADE
          |
          v
       Deliver Decision
          |
          v
       Skip Execution
          |
          v
       Complete Pair
```

After the pair finishes, the Workflow moves to the next pair.

### Important Rules

- BUY continues to Trade Execution.
- NO_TRADE skips Trade Execution.
- Both decisions are delivered to the frontend.
- NO_TRADE is a valid trading outcome, not a technical failure.
- A failed pair must not automatically prevent the remaining pairs from being processed.
- Each pair's results must remain independently identifiable.

---

## 8. Trading Strategy

The strategy uses multiple timeframes.

### 8.1 Four-Hour Timeframe — Main Bullish Filter

The 4H timeframe determines whether the market has a bullish structure.

Conditions:

1. EMA 9 > EMA 21.
2. RSI 14 > 50.
3. Market structure must show Higher Highs (HH) and Higher Lows (HL).

Swing high and swing low identification uses two candles on each side of the candidate candle.

Only confirmed swings and closed candles are used.

### 8.2 One-Hour Timeframe — Support Zone

The 1H timeframe identifies a valid support zone.

Requirements:

- At least two distinct price reactions.
- The reactions must support the validity of the zone.
- RSI should recover within the 30–50 range.

### 8.3 Fifteen-Minute Timeframe — Bullish Confirmation

Look for:

- Hammer pattern, or
- Bullish Engulfing pattern.

The candle must close before the pattern is accepted.

Breakout confirmation is also required.

### 8.4 Five-Minute Timeframe — Entry Timing

The 5M timeframe is used to identify the entry timing after higher-timeframe conditions have been satisfied.

The entry must follow the approved confirmation rules rather than relying on an unclosed candle.

---

## 9. Risk Management

Risk management is applied before order execution.

### Position Sizing

Maximum planned risk:

`0.5% of account equity per trade`

Position quantity must be calculated from:

- Account equity
- Entry price
- Stop-loss price
- Trading fees
- Estimated slippage

### Stop Loss

Stop loss is based on the relevant swing low with an additional buffer.

### Take Profit

Take profit is based on the next relevant resistance level.

### Execution Rules

- Spot trading only.
- No leverage.
- No futures.
- Validate balance before placing an order.
- Account for fees and slippage.
- Do not execute a trade if risk requirements fail.

---

## 10. Binance Order Execution Reliability

Order execution requires special protection against duplicate orders.

### Idempotency

An execution request must have a stable identifier so that retrying the same request does not create another order.

### Uncertain Order State

If Binance may have accepted an order but the response was lost or unclear:

1. Do not blindly submit another order.
2. Reconcile the existing order using its client order identifier.
3. Check its status and fills.
4. Only proceed when the existing order state is known.

### Execution Result

Store relevant information:

- Order identifier
- Trading pair
- Side
- Quantity
- Price
- Execution status
- Filled quantity
- Fees
- Execution timestamp

---

## 11. Automation Management

Automation is responsible for controlling scheduled trading cycles.

### Main Functions

- START automation.
- STOP automation.
- Display automation status.
- Monitor cycle execution.
- Display cycle history.

### Scheduling

The intended monitoring interval is every 20 minutes.

### Important Separation

Automation Management controls when trading cycles start and stop.

TradingWorkflow controls how each trading cycle processes the five trading pairs.

---

## 12. Trading Cycle and Workflow Data

Each trading cycle must have a persistent record.

### Cycle Information

A cycle should identify:

- Cycle ID
- User ID
- Temporal Workflow ID
- Temporal Run ID
- Start time
- Completion time
- Cycle status
- Error information, when applicable

### Pair Result

Each pair result should identify:

- Trading pair
- Pair status
- Decision: BUY or NO_TRADE
- Signal ID, when available
- Execution result, when available
- Error information, when applicable

### Temporal Workflow Information

**Workflow ID**
Identifies the logical Workflow Execution.

**Run ID**
Identifies a particular execution run of that Workflow.

A Workflow ID may have multiple Run IDs over its lifetime.

### Workflow State

The Workflow may maintain compact execution state such as:

- Current symbol
- Cycle ID
- Pair results
- Overall execution status

Large market data should not be unnecessarily stored in Temporal Event History. Store large datasets externally and pass compact references where appropriate.

---

## 13. Error Handling and Reliability

Technical failures and trading decisions must be treated differently.

### Activity Retries

Activities use Temporal Retry Policies for retryable failures.

The current code example uses:

- Maximum attempts: 3
- Initial retry interval: 2 seconds
- Activity timeout: 5 minutes

These are implementation values from the current code example and remain configurable design values, not permanent business rules.

### Pair-Level Failure

If an Activity exhausts its retries:

- Record the pair as FAILED.
- Preserve the error information.
- Continue to the next pair where safe.

### Important Exception

If order execution has an uncertain state, reconcile the Binance order before continuing with any action that could duplicate it.

### Failure Classification

Keep these outcomes separate:

- COMPLETED
- FAILED
- NO_TRADE

NO_TRADE is a successful strategy outcome.

A technical failure must never be represented as NO_TRADE.

### Cycle Status

The exact overall cycle status model still needs final approval.

Potential statuses include:

- RUNNING
- COMPLETED
- COMPLETED_WITH_ERRORS
- FAILED

---

## 14. Data Flow

The main system data flow:

```text
CoinMarketCap
      |
      v
Market Data Activity
      |
      v
Market Analysis Activity
      |
      v
Trade Decision Activity
      |
      +--------------------+
      |                    |
      v                    v
   BUY                 NO_TRADE
      |                    |
      v                    v
Frontend Delivery     Frontend Delivery
      |
      v
Trade Execution Activity
      |
      v
Binance Spot API
      |
      v
Execution Verification
      |
      v
PostgreSQL
      |
      v
Frontend
```

The Temporal Workflow controls the execution sequence.

Activities perform external operations such as API requests and database interactions.

---

## 15. Database Responsibilities

PostgreSQL is the primary persistent database.

SQLAlchemy is used for database interaction.

The database must support the system's core records, including:

- Users
- Exchange connections
- Subscriptions
- Automation settings
- Trading cycles
- Trading decisions
- Trading signals
- Orders
- Trade execution results
- Notifications

The final database schema, relationships, indexes, and constraints must be designed before implementation.

---

## 16. Security Requirements

- Protect user authentication.
- Store exchange credentials securely.
- Never expose API secrets to the frontend.
- Validate user ownership of trading records.
- Restrict administrative operations.
- Validate all external API responses.
- Apply appropriate authorization before starting or stopping automation.
- Protect sensitive account information.

Binance API credentials should use only the permissions necessary for the required operations.

---

## 17. Project Architecture Principles

The project follows these principles:

1. Modular Monolith.
2. Feature-Based Architecture.
3. Clear separation of responsibilities.
4. Temporal for workflow orchestration.
5. Activities for external I/O operations.
6. Deterministic Python trading logic.
7. Sequential processing of trading pairs.
8. PostgreSQL for persistent data.
9. CoinMarketCap for market data.
10. Binance Spot API for order execution.
11. Frontend and backend communicate through APIs.
12. Trading decisions are separate from order execution.

---

## 18. Explicitly Excluded Technologies and Approaches

The following are not part of the current V2 design:

- Google ADK
- ADK Agents
- Graph-based workflow orchestration
- LLM-based trading decisions
- Binance as the primary market data source
- Futures trading
- Leverage trading
- A separate child Workflow for every trading pair

Temporal is the workflow orchestration system.

---

## 19. Pending Design Decisions

These items require explicit decisions before they become final implementation requirements:

1. Whether frontend decision delivery is a separate Activity or part of the Trade Decision Activity.
2. Final cycle status definitions and transitions.
3. Workflow cancellation and graceful shutdown behavior.
4. Final database schema and relationships.
5. Exact retry policies and timeout values for each Activity.
6. Final scheduling mechanism and protection against overlapping cycles.
7. Final API contracts between frontend and backend.
8. Final notification delivery mechanism.

Do not treat these pending items as already approved.

---

## 20. Final System Summary

Crypto Project V2 is an automated spot-trading platform built with:

- Python and FastAPI for the backend.
- PostgreSQL and SQLAlchemy for persistent storage.
- Temporal for workflow orchestration.
- CoinMarketCap for market data.
- Binance Spot API for order execution.
- Next.js and React for the frontend.
- Deterministic Python logic for trading decisions.
- Modular Monolith + Feature-Based Architecture.

One Temporal TradingWorkflow processes five trading pairs sequentially.

Each pair passes through:

1. Market Data Activity.
2. Market Analysis Activity.
3. Trade Decision Activity.
4. Trade Execution Activity, only when the decision is BUY.

Both BUY and NO_TRADE decisions are delivered to the frontend.

The system is designed to provide reliable automation, controlled execution, transparent trading decisions, and clear separation between market analysis, decision-making, and order execution.

**END OF CRYPTO PROJECT V2 DESIGN**