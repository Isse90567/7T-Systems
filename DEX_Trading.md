Feature 1: Token Discovery
Service Logic Design
1. Purpose
Automatically discover tokens listed on Binance Alpha, receive real-time token events, and deliver relevant token data to the Token Filtering feature.
2. Data Sources
Binance Alpha API: Retrieve token information and perform discovery reconciliation.
Binance Alpha WebSocket: Receive real-time token market events and updates.
3. Core Responsibilities
Binance Alpha Integration
Establish communication with Binance Alpha APIs.
Retrieve the required token information.
Real-Time Event Reception
Maintain a WebSocket connection.
Receive token-related events continuously.
Event Queue Management
Place received events into the Event Queue.
Prevent duplicate event processing.
Manage event delivery and processing order.
Token Event Processing
Extract and normalize relevant token information.
Prepare valid token events for the Token Filtering feature.
Forward processed events internally.
Discovery Reliability
Automatically reconnect after WebSocket disconnections.
Use REST API reconciliation to identify potentially missed updates.
Handle connection failures and processing errors.
4. Discovery Scope
Token Discovery monitors:
Newly listed Binance Alpha tokens.
Existing Binance Alpha tokens generating relevant market activity.
5. Data Persistence
Do not store every discovered token in PostgreSQL.
Use the Event Queue and temporary processing where appropriate.
Redis may be used when temporary state or caching is necessary.
Only forward relevant token data to Token Filtering.
6. Feature Integration
Input: Binance Alpha API and WebSocket events.
Processing: Event Reception → Event Queue → Token Event Processing.
Output: Relevant, normalized token events delivered internally to the Token Filtering feature.
7. Design Boundaries
No dedicated frontend API endpoints.
No dedicated database tables.
No independent user-facing functionality.
Internal communication with other features only.
8. Design Decision
Token Discovery requires Service Logic only. Dedicated API Design and Database Design are not required.

Architecture: Feature-Based Modular Monolith
Feature: 01 – Token Discovery
Status: Agreed Design



Feature 2: Token Filtering
Service Logic Design
1. Purpose
Evaluate discovered Binance Alpha tokens using strict market, liquidity, safety, fraud, and manipulation criteria to identify tokens eligible for automatic BUY execution.
2. Data Sources
Token Discovery: Receives discovered token events.
Binance Alpha API: Provides token market information.
Solana RPC: Provides direct on-chain data for token, wallet, authority, holder, and transaction verification.
3. Core Responsibilities
3.1 Token Data Reception
Receive token events from Token Discovery.
Validate required token identifiers and data.
Prepare tokens for analysis.
3.2 Token Data Enrichment
Retrieve additional market and on-chain information.
Collect only the data required for reliable evaluation.
Avoid unnecessary API and RPC requests.
3.3 Market Analysis & Risk Intelligence
A. Liquidity Analysis
Minimum Liquidity.
Liquidity-to-Market-Cap Ratio.
Liquidity Depth.
Liquidity Stability.
Sudden Liquidity Removal Detection.
B. Trading Volume & Activity Analysis
Minimum 24H Volume.
Minimum 1H Volume.
Trading Activity.
Buy/Sell Volume Ratio.
Number of Buyers and Sellers.
Transaction Frequency.
C. Rug Pull & Fraud Detection
Honeypot and Sell Restriction Detection.
Mint Authority Risk.
Freeze Authority Risk.
Liquidity Removal Risk.
Suspicious Token Authorities.
Malicious Token Behavior.
D. Market Manipulation Detection
Wash Trading Indicators.
Artificial Volume Detection.
Coordinated Buying Activity.
Suspicious Wallet Concentration.
Pump-and-Dump Patterns.
Unusual Price and Volume Spikes.
E. Token & Holder Analysis
Top Holder Concentration.
Dev / Creator Wallet Holdings.
Insider Wallet Activity.
Holder Distribution.
Token Supply Distribution.
Suspicious Wallet Relationships.
F. Market Conditions & Price Analysis
Price Movement and Volatility.
Market Cap Evaluation.
FDV Evaluation.
Abnormal Market Behavior.
Market Activity Consistency.
3.4 Filtering Rules Engine
Apply strict, configurable 7T rules to the analysis results.
Rule categories:
Minimum Requirements.
Liquidity Requirements.
Volume and Trading Activity Requirements.
Token Safety Rules.
Rug Pull and Fraud Prevention Rules.
Market Manipulation Rules.
Holder Distribution Rules.
Market Conditions Rules.
Critical Rule: A token that violates a critical safety rule must be rejected, regardless of its liquidity, volume, or market capitalization.
3.5 Buy Eligibility Decision
Generate one of four possible outcomes:
QUALIFIED: Meets all required BUY conditions and can proceed to Trade Execution.
REJECTED: Violates one or more mandatory filtering rules.
PENDING: Required information is missing, incomplete, or awaiting verification.
EXPIRED: Exceeds the permitted evaluation period.
Every decision must include its outcome and the reasons behind it.
3.6 Filtering Lifecycle Management
Prevent duplicate BUY eligibility events.
Re-evaluate tokens when relevant new data arrives.
Manage missing data, timeouts, API failures, and RPC failures.
Forward only eligible tokens to Trade Execution.
Ensure previously rejected or expired tokens are not accidentally executed.
4. Processing Flow
Token Discovery
→ Token Data Reception
→ Token Data Enrichment
→ Market Analysis & Risk Intelligence
→ Filtering Rules Engine
→ Buy Eligibility Decision
→ Qualified Tokens → Trade Execution
5. Data Reliability & Safety
Use Binance Alpha for market information.
Use Solana RPC for direct on-chain verification.
Do not assume unavailable data is safe.
Missing critical safety information must not result in automatic BUY approval.
Distinguish confirmed risks from suspicious indicators.
Avoid unnecessary repeated data requests.
6. Feature Boundaries
Token Filtering evaluates tokens and determines BUY eligibility.
It does not execute BUY or SELL transactions.
Trade Execution is responsible for transaction execution.
Blockchain Monitoring is responsible for post-execution transaction and position monitoring.
7. Design Decision
Token Filtering is responsible for comprehensive token analysis, strict filtering rules, risk detection, and BUY eligibility decisions.
Architecture: Feature-Based Modular Monolith
Feature: 02 – Token Filtering
Status: Agreed Service Logic Design


Feature 2: Token Filtering
Database Schema Design
1. token_evaluations
Purpose: Store the final evaluation results for each discovered token.
Fields:
id: UUID, Primary Key.
chain_id: VARCHAR, blockchain identifier.
token_address: VARCHAR, token contract address.
token_symbol: VARCHAR, token symbol.
token_name: VARCHAR, token name.
rule_version: VARCHAR, version of filtering rules used.
discovery_event_id: VARCHAR, reference to the originating discovery event.
decision: VARCHAR, QUALIFIED, REJECTED, PENDING, or EXPIRED.
evaluated_at: TIMESTAMPTZ, evaluation timestamp.
expires_at: TIMESTAMPTZ, evaluation expiration time.
summary: TEXT, evaluation summary.
created_at: TIMESTAMPTZ, record creation timestamp.
Constraints & Indexes:
Primary Key: id.
Index on (chain_id, token_address).
Index on decision.
Index on evaluated_at.
decision must contain only valid decision states.
2. token_evaluation_findings
Purpose: Store individual rule evaluation results and the reasons behind each decision.
Fields:
id: UUID, Primary Key.
evaluation_id: UUID, Foreign Key referencing token_evaluations.id.
rule_code: VARCHAR, unique identifier of the evaluated rule.
category: VARCHAR, LIQUIDITY, VOLUME, SAFETY, FRAUD, MANIPULATION, HOLDERS, or MARKET.
result: VARCHAR, PASS, FAIL, WARNING, or UNKNOWN.
severity: VARCHAR, CRITICAL, HIGH, MEDIUM, or LOW.
observed_value: JSONB, actual observed value.
expected_value: JSONB, expected threshold or condition.
reason: TEXT, explanation of the rule result.
created_at: TIMESTAMPTZ, record creation timestamp.
Constraints & Indexes:
Primary Key: id.
Foreign Key: evaluation_id references token_evaluations.id.
Index on evaluation_id.
Index on rule_code.
Index on result.
3. Relationships
One token_evaluations record can have multiple token_evaluation_findings records.
Every finding belongs to exactly one evaluation.
Deleting an evaluation should cascade-delete its findings.
4. Data Persistence Rules
Do not store every discovered token.
Do not store raw Binance Alpha WebSocket events.
Do not store complete Solana RPC responses.
Store evaluation decisions and their relevant findings only.
Filtering rules remain in Backend Service Logic, not PostgreSQL.
Record the rule_version used for each evaluation.
5. Design Decision
Total Tables: 2
token_evaluations
token_evaluation_findings
Architecture: Feature-Based Modular Monolith
Feature: 02 – Token Filtering
Database: PostgreSQL
Status: Agreed Design


Feature 3: Trade Execution — API Design
Purpose
Provide User-Facing APIs that allow users to manage their connected Solana wallet, control automatic trading, and view their BUY execution history.
Trading configurations are predefined and managed by 7T. Users cannot create or modify trading configurations.
1. Wallet Management API
Allows users to manage the Solana wallet used for automatic trading.
GET /api/v1/trading/wallet
Retrieve the connected Solana wallet information.
POST /api/v1/trading/wallet/connect
Connect a Solana wallet to the user's account.
DELETE /api/v1/trading/wallet/disconnect
Disconnect the currently connected wallet.
GET /api/v1/trading/wallet/balance
Retrieve the connected wallet's SOL balance.
2. Trading Control API
Allows users to control automatic trading.
GET /api/v1/trading/status
Retrieve the current automatic trading status.
POST /api/v1/trading/enable
Enable automatic trading for the user.
POST /api/v1/trading/disable
Disable automatic trading for the user.
3. Execution History API
Allows users to view their BUY execution records.
GET /api/v1/trading/executions
Retrieve the user's BUY execution history.
Support pagination and filtering by status, token, and date range.
GET /api/v1/trading/executions/{execution_id}
Retrieve detailed information about a specific BUY execution.
Execution details should include:
Token name and address.
Wallet address.
Actual SOL amount spent.
Actual token amount received.
Execution price.
Transaction signature.
Execution status.
Failure reason, if applicable.
Execution timestamp.
API Design Rules
Trading configurations are predefined and managed by 7T.
Users cannot create, edit, or delete trading configurations.
Users can only connect or disconnect their wallet and enable or disable automatic trading.
Users cannot manually submit BUY or SELL requests through this feature.
Automatic BUY execution is initiated by the Token Filtering process after a token qualifies.
Private keys must never be exposed to the frontend or stored in PostgreSQL as plaintext.
Wallet signing must use a secure signing mechanism with explicit user authorization.
Summary
Feature 3 provides 9 User-Facing API Endpoints:
Wallet Management: 4 endpoints.
Trading Control: 3 endpoints.
Execution History: 2 endpoints.
Total: 9 endpoints.


Feature 3: Trade Execution — Database Schema
Purpose
Store essential data required to manage user trading accounts, track BUY executions, maintain transaction history, prevent duplicate executions, and monitor transaction attempts.
The database schema consists of three tables:
user_trading_accounts
trade_executions
execution_attempts

1. user_trading_accounts
Purpose
Store the user's connected Solana wallet information and automatic trading status.
Fields
id — UUID, Primary Key.
user_id — UUID, identifies the account owner.
wallet_address — VARCHAR, connected Solana wallet address.
wallet_network — VARCHAR, SOLANA.
wallet_status — VARCHAR, CONNECTED / DISCONNECTED.
auto_trading_enabled — BOOLEAN, TRUE / FALSE.
connected_at — TIMESTAMPTZ.
disconnected_at — TIMESTAMPTZ, nullable.
created_at — TIMESTAMPTZ.
updated_at — TIMESTAMPTZ.
Database Rules
Each trading account belongs to one user.
A user can have only one active trading wallet at a time.
Wallet addresses must be validated before connection.
Disconnecting a wallet must disable automatic trading.
Private keys and seed phrases must never be stored in this table.

2. trade_executions
Purpose
Store every BUY execution request received from Token Filtering and its final execution result.
Fields
id — UUID, Primary Key.
user_id — UUID, identifies the user.
token_address — VARCHAR, token contract address.
token_symbol — VARCHAR, token symbol.
token_name — VARCHAR, token name.
wallet_address — VARCHAR, wallet used for execution.
chain_id — VARCHAR, Solana network identifier.
buy_amount_sol — NUMERIC, planned SOL amount.
actual_sol_spent — NUMERIC, actual SOL amount spent.
actual_token_received — NUMERIC, actual token amount received.
execution_price — NUMERIC, actual execution price.
slippage — NUMERIC, actual execution slippage.
status — VARCHAR, PENDING / PROCESSING / SUCCESS / FAILED / EXPIRED.
failure_reason — TEXT, nullable.
discovery_event_id — VARCHAR, reference to the originating discovery event.
created_at — TIMESTAMPTZ.
started_at — TIMESTAMPTZ, nullable.
completed_at — TIMESTAMPTZ, nullable.
Database Rules
Each execution belongs to one user.
Every execution must have a unique execution ID.
Duplicate BUY requests must be prevented through idempotency protection.
Execution status must be restricted to valid states.
Actual execution values must be recorded after successful transaction confirmation.
Failure reasons must be recorded when execution fails.
Execution history must remain available to the user.

3. execution_attempts
Purpose
Track individual transaction attempts associated with a BUY execution.
One BUY execution can have multiple attempts when safe retries are necessary.
Fields
id — UUID, Primary Key.
execution_id — UUID, Foreign Key referencing trade_executions.id.
attempt_number — INTEGER, sequential attempt number.
transaction_signature — VARCHAR, Solana transaction signature, nullable.
status — VARCHAR, CREATED / BROADCASTED / CONFIRMED / FAILED / UNKNOWN.
error_message — TEXT, nullable.
blockhash — VARCHAR, nullable.
created_at — TIMESTAMPTZ.
broadcasted_at — TIMESTAMPTZ, nullable.
confirmed_at — TIMESTAMPTZ, nullable.
Database Rules
Each attempt belongs to one execution.
One execution can have multiple attempts.
Each attempt must have a unique attempt number within its execution.
Transaction signatures should be unique when present.
An UNKNOWN transaction must be verified on Solana Blockchain before another attempt is initiated.
Failed attempts must remain recorded for auditing and troubleshooting.

Relationships
user_trading_accounts.user_id identifies the user who owns the trading account.
trade_executions.user_id identifies the user who owns each BUY execution.
execution_attempts.execution_id references trade_executions.id.
Relationship structure:
One user can have a trading account.
One user can have multiple trade executions.
One trade execution can have multiple execution attempts.

Indexes and Constraints
user_trading_accounts
Unique constraint on user_id if the system allows only one trading account per user.
Index on wallet_address.
Index on wallet_status.
trade_executions
Index on user_id.
Index on token_address.
Index on status.
Index on created_at.
Unique constraint on the execution idempotency key.
execution_attempts
Index on execution_id.
Unique constraint on (execution_id, attempt_number).
Unique constraint on transaction_signature when it is not NULL.
Index on status.

Data Persistence Rules
The following data must not be stored in PostgreSQL:
Wallet private keys.
Seed phrases.
Current SOL balance, because it can be retrieved from Solana RPC.
Complete raw Binance Web3 API responses.
Complete raw Solana RPC responses.
Default trading configurations managed by 7T.
Security and Reliability
Never expose private keys or seed phrases to the frontend.
Never store private keys or seed phrases as plaintext in PostgreSQL.
Protect execution records from unauthorized user access.
Prevent duplicate BUY execution through idempotency controls.
Verify uncertain transaction outcomes directly on Solana Blockchain before retrying.
Preserve transaction attempts for auditing and troubleshooting.

Summary
Feature 3 uses three database tables:
user_trading_accounts — User wallet information and automatic trading status.
trade_executions — BUY execution requests, statuses, and results.
execution_attempts — Individual blockchain transaction attempts and their outcomes.
The database stores essential execution and wallet-management records without storing sensitive wallet credentials or unnecessary external API data.


Feature 3: Trade Execution
Service Logic Design
1. Purpose
Automatically execute BUY transactions for tokens approved by Token Filtering, using Binance Web3 API and the user's Solana wallet.
2. Core Responsibilities
2.1 Buy Request Reception
Receive QUALIFIED tokens from Token Filtering.
Validate incoming BUY requests.
Prevent duplicate BUY requests.
Ensure requests have not expired.
Verify that the token is eligible for execution.
2.2 Wallet Management
Identify the user's connected Solana wallet.
Validate the wallet address and network.
Ensure the wallet supports automatic transaction signing.
Verify sufficient SOL balance for the BUY amount and transaction fees.
Securely manage wallet signing credentials.
2.3 Trade Validation
Validate the configured BUY amount.
Check available SOL balance.
Enforce maximum slippage limits.
Validate transaction limits and risk restrictions.
Recheck token eligibility before execution.
2.4 Swap Preparation
Use Binance Web3 API to prepare the BUY transaction.
Request a swap quote.
Validate the exchange rate.
Check price impact.
Verify expected token output.
Retrieve swap instructions.
Ensure the quote has not expired.
2.5 Automatic Transaction Signing
Prepare the transaction for signing.
Use a secure wallet signing mechanism.
Execute signing automatically without manual confirmation for every trade.
Protect private keys and wallet credentials.
Never store private keys in PostgreSQL or expose them to the frontend.
2.6 Transaction Broadcasting & Execution
Broadcast signed transactions to the Solana Blockchain.
Retrieve the transaction signature.
Handle failed transactions.
Prevent duplicate BUY execution.
Manage retries safely.
Verify transaction status before retrying uncertain executions.
2.7 Execution Result Management
Record BUY execution results.
Manage SUCCESS, FAILED, PENDING, and EXPIRED states.
Forward transaction details to Blockchain Monitoring.
Provide relevant execution information, including:
Transaction signature.
Token address.
Wallet address.
Actual token amount received.
Actual SOL amount spent.
Execution price.
Transaction status.
3. Execution Flow
Token Filtering (QUALIFIED)
→ Buy Request Reception
→ Wallet & Balance Validation
→ Trade Validation
→ Binance Web3 API (Swap Preparation)
→ Automatic Wallet Signing
→ Transaction Broadcasting
→ Execution Result Management
→ Blockchain Monitoring
4. Execution Safety & Reliability
Automatic BUY without manual confirmation for every trade.
Secure wallet signing and private-key management.
No private keys stored in PostgreSQL or exposed to the frontend.
Enforce configured slippage and transaction limits.
Prevent duplicate BUY transactions.
Verify uncertain transaction outcomes before retrying.
Handle API failures, signing failures, and blockchain errors safely.
5. Feature Boundaries
Trade Execution is responsible for BUY transaction preparation, signing, broadcasting, and execution results.
Token Filtering is responsible for determining BUY eligibility.
Blockchain Monitoring is responsible for independent transaction verification and post-execution monitoring.
Binance Web3 API provides swap preparation and broadcasting capabilities.
The user's Solana wallet provides transaction signing and holds the funds and purchased tokens.
6. Design Decision
Trade Execution performs automatic BUY transactions for qualified tokens using Binance Web3 API and the user's Solana wallet.
Architecture: Feature-Based Modular Monolith
Feature: 03 – Trade Execution
Status: Agreed Service Logic Design


Feature 4: Blockchain Monitoring — Service Logic
Purpose
Independently monitor and verify BUY transactions executed by the Trade Execution feature on Solana Blockchain.
The primary responsibility is to ensure that every BUY execution is accurately confirmed, reconciled, and recorded based on actual on-chain data.
Solana RPC is the primary data source for independent blockchain verification.
1. Transaction Monitoring
Responsibilities:
Receive transaction details from Trade Execution.
Monitor submitted Solana transaction signatures.
Track transaction confirmation status.
Detect successful and failed transactions.
Handle pending and unresolved transactions.
Identify transactions that fail or expire without successful confirmation.
Prevent duplicate transaction processing.
Continue monitoring until the transaction reaches a verifiable outcome.
2. Independent Transaction Verification
Responsibilities:
Independently verify BUY transactions directly on Solana Blockchain using Solana RPC.
Confirm whether each transaction was successfully executed.
Verify the wallet involved in the transaction.
Verify the purchased token address.
Retrieve the actual SOL amount spent.
Retrieve the actual token amount received.
Verify transaction fees.
Retrieve relevant on-chain transaction details.
Distinguish successful, failed, and unresolved transactions.
Avoid relying exclusively on Binance Web3 API execution responses.
3. Execution Reconciliation
Responsibilities:
Compare blockchain-verified transaction results with Trade Execution records.
Verify actual SOL spent against the recorded execution amount.
Verify actual token received against the recorded token amount.
Compare transaction signatures.
Identify missing or inconsistent transaction information.
Detect discrepancies between reported execution results and actual on-chain results.
Record reconciliation outcomes.
Report discrepancies for investigation and correction.
Ensure the final execution records reflect verified blockchain results.
4. Monitoring Reliability & Recovery
Responsibilities:
Maintain reliable Solana RPC connectivity.
Handle RPC errors and rate limits.
Reconnect WebSocket subscriptions when disconnected.
Recover missed transaction updates through RPC reconciliation.
Retry temporary monitoring failures safely.
Continue tracking unresolved transactions.
Maintain monitoring checkpoints and processing state.
Prevent duplicate transaction verification and reconciliation.
Ensure monitoring can resume safely after worker or service restarts.

Data Sources
Primary Data Source: Solana RPC
Used for:
Transaction confirmation and verification.
On-chain transaction details.
Actual SOL spent.
Actual token amount received.
Transaction fees.
Blockchain transaction status.
Blockchain Network: Solana
All independent transaction verification and reconciliation must rely on actual Solana Blockchain data.

Feature Boundaries
Token Discovery discovers Binance Alpha tokens.
Token Filtering evaluates tokens and determines BUY eligibility.
Trade Execution prepares, signs, and broadcasts BUY transactions.
Blockchain Monitoring independently verifies and reconciles executed BUY transactions.
Blockchain Monitoring does not initiate BUY or SELL transactions.
Blockchain Monitoring does not determine token BUY eligibility.
Blockchain Monitoring does not manage trading configurations.
General wallet balance monitoring, portfolio display, token balance display, and transaction history display are not responsibilities of this feature because users can access this information through their connected wallet.

Summary
Feature 4: Blockchain Monitoring consists of four services:
Transaction Monitoring.
Independent Transaction Verification.
Execution Reconciliation.
Monitoring Reliability & Recovery.
Its primary responsibility is to independently verify BUY transactions and ensure that Trade Execution records accurately reflect the actual results on Solana Blockchain.



Feature 4: Blockchain Monitoring — Database Schema
Purpose
Store independently verified Solana Blockchain transaction results for BUY executions.
The database contains one table:
blockchain_verifications

1. blockchain_verifications
Purpose
Store the results of independent blockchain verification for each BUY execution.
Fields
id — UUID, Primary Key.
execution_id — UUID, Foreign Key referencing trade_executions.id.
transaction_signature — VARCHAR, Solana transaction signature.
wallet_address — VARCHAR, wallet involved in the transaction.
token_address — VARCHAR, purchased token address.
verification_status — VARCHAR, VERIFIED / FAILED / PENDING / DISCREPANCY.
actual_sol_spent — NUMERIC, actual SOL amount spent according to Solana Blockchain.
actual_token_received — NUMERIC, actual token amount received according to Solana Blockchain.
transaction_fee — NUMERIC, actual transaction fee.
block_slot — BIGINT, Solana block slot containing the transaction.
block_time — TIMESTAMPTZ, blockchain transaction timestamp.
verified_at — TIMESTAMPTZ, verification timestamp.
created_at — TIMESTAMPTZ.
Database Rules
Each verification record must reference an existing Trade Execution record.
Each BUY execution should have one primary verification record.
Transaction signatures must be unique when present.
Verification status must be restricted to valid states.
Actual transaction amounts must come from verified on-chain data.
Unresolved transactions must remain PENDING until their outcome can be determined.
DISCREPANCY must indicate that blockchain results do not match the Trade Execution records.
Verification records must be retained for auditing and troubleshooting.

Indexes and Constraints
Foreign key index on execution_id.
Index on transaction_signature.
Index on verification_status.
Index on verified_at.
Unique constraint on execution_id if the system maintains exactly one primary verification record per execution.
Unique constraint on transaction_signature when it is not NULL.

Data Persistence Rules
The following data must not be stored in this table:
Wallet private keys or seed phrases.
General wallet balances.
General token balances.
Complete raw Solana RPC responses.
Raw WebSocket events.
General wallet transaction history.
Only essential blockchain verification results should be persisted.

Feature Relationship
blockchain_verifications.execution_id references trade_executions.id from Feature 3: Trade Execution.
The relationship connects each independently verified blockchain transaction to its original BUY execution.

Summary
Feature 4 uses one database table:
blockchain_verifications
This table stores independent blockchain verification results, actual transaction amounts, transaction fees, confirmation information, and discrepancies.
Execution reconciliation remains part of Blockchain Monitoring Service Logic and does not require a separate database table.



Temporal Workflow Design Plan
Project: Solana Token Trading Automation
1. Purpose
Design a complete Temporal Workflow Architecture for the project using Python and Temporal.
The objective is to define how Temporal orchestrates the four project features, manages asynchronous operations, handles failures, and ensures reliable execution across the entire system.
The Temporal design must be completed and agreed upon before implementation begins.

2. Design Methodology
The Temporal Workflow Design process will be divided into four phases.
Phase 1: Overall Temporal Architecture
First, define the overall Temporal architecture before designing individual feature workflows.
Areas to define:
Required Temporal Workflows.
Required Activities.
Workflow responsibilities and boundaries.
Worker architecture.
Task Queue architecture.
Workflow execution model.
Event-driven and asynchronous processing.
Workflow communication and coordination.
Retry policies and timeout strategies.
Failure handling and recovery mechanisms.
Idempotency and duplicate execution prevention.
Objective: Establish the overall Temporal architecture and understand how all four features will be orchestrated.
Phase 2: Feature-Based Workflow Design
Design the Temporal workflows for each feature individually.
Feature 1: Token Discovery
Existing Service Logic includes:
Binance Alpha API Integration.
Real-Time Event Reception.
Event Queue Management.
Token Event Processing.
Discovery Reliability.
Workflow design must define how token discovery operations are orchestrated and how discovered token events are delivered to Token Filtering.
Feature 2: Token Filtering
Existing Service Logic includes:
Token Data Reception.
Token Data Enrichment.
Market Analysis & Risk Intelligence.
Filtering Rules Engine.
Buy Eligibility Decision.
Filtering Lifecycle Management.
Workflow design must define how token evaluation is orchestrated, how incomplete evaluations are handled, and how qualified tokens proceed to Trade Execution.
Feature 3: Trade Execution
Existing Service Logic includes:
Buy Request Reception.
Wallet Management.
Trade Validation.
Swap Preparation.
Automatic Transaction Signing.
Transaction Broadcasting & Execution.
Execution Result Management.
Workflow design must define how automatic BUY execution is orchestrated, including secure signing, transaction broadcasting, safe retries, and execution result management.
Feature 4: Blockchain Monitoring
Existing Service Logic includes:
Transaction Monitoring.
Independent Transaction Verification.
Execution Reconciliation.
Monitoring Reliability & Recovery.
Workflow design must define how submitted transactions are independently monitored and verified through Solana RPC, and how blockchain results are reconciled with Trade Execution records.
For each feature, define:
Workflow name and purpose.
Workflow trigger.
Workflow inputs and outputs.
Activities and their responsibilities.
Activity execution sequence.
Retry policies and timeouts.
Failure handling and recovery.
Workflow completion conditions.
Required Temporal mechanisms.
Phase 3: Cross-Feature Orchestration
Define how the four feature workflows coordinate and operate as one complete system.
Overall business flow:
Token Discovery → Token Filtering → Trade Execution → Blockchain Monitoring
Areas to define:
Communication between feature workflows.
Event and data transfer between features.
Workflow initiation and completion.
Parent and child workflow relationships, if required.
Signal and Query usage, if required.
Duplicate event prevention.
Idempotency across feature boundaries.
Failure propagation and isolation.
Recovery after worker or service interruptions.
Handling concurrent tokens and multiple user executions.
Objective: Ensure that all feature workflows operate reliably as one coordinated trading system.
Phase 4: Final Temporal Architecture Document
Combine all approved design decisions into one comprehensive Temporal Architecture document.
The final document must include:
Overall Temporal Architecture.
Workflow Definitions.
Activity Definitions.
Worker Architecture.
Task Queue Architecture.
Workflow Communication.
Cross-Feature Orchestration.
Retry Policies.
Timeout Policies.
Failure Handling.
Idempotency.
Recovery & Reliability.

3. Design Principles
The Temporal architecture must follow these principles:
Use Python SDK for Temporal implementation.
Use Temporal for durable workflow orchestration.
Keep business logic inside feature services and Activities.
Keep Workflows deterministic.
Perform external API calls, database operations, and blockchain interactions inside Activities.
Use appropriate Activity retry policies and timeouts.
Ensure Activities are idempotent where necessary.
Prevent duplicate BUY execution.
Handle uncertain blockchain transaction outcomes safely.
Never automatically rebroadcast an uncertain transaction without checking its on-chain status.
Avoid unnecessary Workflows and Activities.
Maintain clear responsibilities between the four features.
Design for reliability, recoverability, and future scalability.

4. Collaboration & Approval Process
The design must follow this process:
Present the proposed architecture.
Review and discuss the proposal.
Identify missing responsibilities or unnecessary complexity.
Agree on the final design.
Create the approved documentation.
Proceed to the next design phase.
No implementation or coding should begin before the complete Temporal Workflow Design has been reviewed and approved.

5. Expected Outcome
At the end of this process, we must have a complete and agreed Temporal Workflow Architecture that explains:
What Temporal Workflows exist.
What each Workflow is responsible for.
What Activities are required.
How Workers execute the Activities.
How Task Queues are organized.
How the four features coordinate.
How failures, retries, and recoveries are handled.
How the system prevents duplicate operations and unsafe transaction retries.
The final architecture must be practical, reliable, maintainable, and suitable for the project's future growth.


Frontend Features Design
Project: 7T Solana Trading Bot
Purpose
Define the six main frontend features required to provide users with a clear interface for managing their connected Solana wallet, controlling automatic trading, viewing BUY executions, tracking purchased tokens, and receiving important notifications.
The frontend must reflect the capabilities and responsibilities of the backend features.

1. Dashboard
Purpose
Provide users with an overview of their trading bot and its current activity.
Main Components
Bot Status: ACTIVE / INACTIVE.
Connected Wallet Summary.
Trading Activity Overview.
Recent BUY Executions.
Important Alerts and Notifications.
Trading Readiness Status.

2. Wallet Management
Purpose
Allow users to connect and manage the Solana wallet used by the trading bot.
Main Components
Connect Solana Wallet.
Display Connected Wallet Address.
Disconnect Wallet.
Display Wallet Connection Status.
Display Wallet Authorization Status.

3. Bot Management
Purpose
Allow users to control automatic trading.
Main Components
Enable Automatic Trading.
Disable Automatic Trading.
Display Current Bot Status.
Display Trading Readiness.
Display Reasons Why Trading Cannot Start.
Business Rules
Users can enable or disable automatic trading.
Trading cannot start without a valid connected wallet and required authorization.
Trading configurations are predefined and managed by 7T.
Users cannot modify default trading configurations.

4. Trading History
Purpose
Allow users to view and review all BUY executions performed by the trading bot.
Main Components
All BUY Executions.
Successful Executions.
Failed Executions.
Pending Executions.
Execution Details.
Transaction Signatures.
Execution Timestamps.
Failure Reasons, where applicable.

5. Purchased Tokens
Purpose
Display tokens purchased automatically by the trading bot for the user.
This feature focuses specifically on purchases made through the platform, not the user's entire wallet portfolio.
Main Components
Purchased Token List.
Token Name.
Token Symbol.
Token Address.
BUY Execution Information.
Link to View Token on Solana Explorer.

6. Notifications & Alerts
Purpose
Keep users informed about important trading and wallet-related events.
Main Components
Successful BUY Notifications.
Failed BUY Notifications.
Transaction Verification Updates.
Wallet Disconnected Alerts.
Bot Disabled Notifications.
Trading Unavailable Alerts.

Frontend Business Rules
Users cannot manually submit BUY or SELL requests.
Users cannot modify default trading configurations.
Automatic BUY execution is initiated by the backend after Token Filtering approves a token.
Users can only control automatic trading through the available enable and disable controls.
Wallet connection and authorization must be completed before automatic trading can operate.
Trading History displays executions performed by the platform.
Purchased Tokens displays purchases made through the platform, not general wallet holdings.
Notifications must communicate important events and execution outcomes.

Summary
The 7T Solana Trading Bot frontend consists of six main features:
Dashboard.
Wallet Management.
Bot Management.
Trading History.
Purchased Tokens.
Notifications & Alerts.
These six features define the main user-facing functionality of the platform.
Detailed UI/UX design, page layouts, components, navigation, and frontend implementation specifications will be defined separately for each feature before coding begins.


7T Solana Trading Bot
Tech Stack & System Architecture Design
1. Architecture Overview
The 7T Solana Trading Bot will use a Feature-Based Modular Monolith Architecture.
The system will be organized into independent business features within one backend application.
Each feature will own its service logic, database interactions, and internal responsibilities. Features will communicate through clearly defined internal interfaces and events.
The architecture must support:
Reliable automated BUY execution.
Independent blockchain transaction verification.
Background processing and orchestration.
Secure wallet signing.
Real-time event processing.
Future scalability.
Easy maintenance and extension.
Reuse of shared infrastructure across future 7T projects.
2. Backend Tech Stack
2.1 Programming Language
Python
Python will be the primary backend programming language.
Reasons:
Strong ecosystem for blockchain integrations.
Suitable for API development and automation.
Strong support for asynchronous processing.
Compatible with Temporal.
Extensive libraries for data processing and integrations.
2.2 Backend Framework
FastAPI
FastAPI will handle the backend HTTP API.
Responsibilities:
User-facing REST APIs.
Authentication integration.
Request validation.
API response management.
Backend-to-frontend communication.
API documentation.
2.3 Database
PostgreSQL
PostgreSQL will be the primary persistent database.
It will store important business data, including:
User trading accounts.
Trade executions.
Execution attempts.
Token evaluations.
Token evaluation findings.
Blockchain verification records.
SQLAlchemy will be used as the ORM, with Alembic for database migrations.
2.4 Cache and Event Queue
Redis
Redis will provide temporary data storage and event-processing infrastructure where appropriate.
Responsibilities:
Temporary token data.
Event queue support.
Caching frequently accessed data.
Temporary processing state.
Deduplication support where appropriate.
Lightweight coordination between services.
Redis will not replace PostgreSQL as the persistent source of truth.
2.5 Workflow Orchestration
Temporal
Temporal will orchestrate long-running and reliable backend workflows.
Responsibilities:
Token discovery processing coordination.
Token filtering orchestration.
Automated BUY execution workflows.
Blockchain transaction monitoring workflows.
Retry management.
Timeout management.
Workflow recovery after service restarts.
Execution state coordination.
External API requests, database operations, wallet signing, and blockchain interactions must run inside Temporal Activities.
Temporal Workflows must remain deterministic.
Sensitive private keys, seed phrases, and signing credentials must never be stored in Temporal Workflow History.
3. Backend Feature Architecture
The backend will contain exactly four main business features.
Feature 1: Token Discovery
Responsibilities:
Binance Alpha API integration.
Binance Alpha WebSocket integration.
Real-time event reception.
Event queue management.
Token event processing.
Discovery reliability and recovery.
External integrations:
Binance Alpha API.
Binance Alpha WebSocket.
Internal output:
Normalized token discovery events delivered to Token Filtering.
Persistence:
No dedicated PostgreSQL tables.
Feature 2: Token Filtering
Responsibilities:
Token data reception.
Token data enrichment.
Market analysis and risk intelligence.
Liquidity and volume analysis.
Fraud and rug-pull detection.
Market manipulation detection.
Holder analysis.
Filtering Rules Engine.
BUY eligibility decisions.
Filtering lifecycle management.
External integrations:
Binance Alpha API.
Solana RPC.
Database tables:
token_evaluations
token_evaluation_findings
Internal output:
Only QUALIFIED tokens are forwarded to Trade Execution.
Feature 3: Trade Execution
Responsibilities:
BUY request reception.
Wallet management.
Trade validation.
Swap preparation.
Automatic transaction signing.
Transaction broadcasting.
Execution result management.
External integrations:
Binance Web3 API.
Solana wallet signing infrastructure.
Solana Blockchain.
Database tables:
user_trading_accounts
trade_executions
execution_attempts
API:
Wallet Management endpoints.
Trading Control endpoints.
Execution History endpoints.
Security:
Private keys must never be exposed to the frontend.
Private keys must never be stored in plaintext in PostgreSQL.
Signing must use a secure signing mechanism with explicit user authorization.
Feature 4: Blockchain Monitoring
Responsibilities:
Transaction monitoring.
Independent transaction verification.
Execution reconciliation.
Monitoring reliability and recovery.
External integration:
Solana RPC.
Database table:
blockchain_verifications
Internal output:
Verified blockchain execution results and discrepancy information.
4. Frontend Tech Stack
4.1 Framework
Next.js
Next.js will be used to build the frontend application.
4.2 Programming Language
TypeScript
TypeScript will provide type safety across frontend components, API communication, and application state.
4.3 UI Framework
React
React will be used to build reusable UI components and application interfaces.
4.4 Styling
Tailwind CSS
Tailwind CSS will handle styling and responsive layouts.
4.5 UI Components
shadcn/ui
shadcn/ui will provide reusable interface components, including:
Buttons.
Dialogs.
Dropdowns.
Forms.
Cards.
Tables.
Notifications.
Navigation components.
4.6 State Management
Zustand
Zustand will manage client-side application state where shared state is needed.
4.7 Server Data Management
TanStack Query
TanStack Query will manage server data:
API requests.
Data caching.
Background refetching.
Loading and error states.
Query invalidation.
Mutation management.
5. Frontend Feature Architecture
The frontend will contain exactly six main features.
Feature 1: Dashboard
Displays:
Bot status.
Connected wallet summary.
Trading activity overview.
Recent BUY executions.
Important alerts.
Trading readiness status.
Feature 2: Wallet Management
Provides:
Connect Solana Wallet.
Display connected wallet address.
Disconnect wallet.
Wallet connection status.
Wallet authorization status.
Feature 3: Bot Management
Provides:
Enable automatic trading.
Disable automatic trading.
Current bot status.
Trading readiness.
Reasons trading cannot start.
Trading configurations remain managed by 7T.
Feature 4: Trading History
Displays:
BUY executions.
Successful, failed, and pending executions.
Execution details.
Transaction signatures.
Timestamps.
Failure reasons.
Feature 5: Purchased Tokens
Displays tokens purchased through the 7T platform.
It does not represent the user's entire Solana wallet portfolio.
Feature 6: Notifications & Alerts
Displays:
Successful BUY notifications.
Failed BUY notifications.
Transaction verification updates.
Wallet disconnection alerts.
Bot disabled alerts.
Trading availability alerts.
6. External Integrations
6.1 Binance Alpha
Used for:
Token information.
Token discovery.
Real-time token events.
Market data enrichment.
6.2 Binance Web3 API
Used for:
Swap quote retrieval.
Swap instruction preparation.
Transaction broadcasting where supported.
The API does not replace the user's wallet signing mechanism.
Token execution availability must be checked before attempting a BUY.
6.3 Solana RPC
Used for:
On-chain token information.
Token and holder verification.
Transaction status monitoring.
Independent transaction verification.
Actual execution data retrieval.
Blockchain reconciliation.
6.4 Solana Wallet Signing Infrastructure
Responsible for:
Secure transaction signing.
Authorized automatic signing.
Protecting private keys.
Managing signing permissions and limits.
The signing mechanism must support automated execution without requiring manual wallet confirmation for every BUY.
7. Infrastructure & DevOps
7.1 Docker
Docker will containerize the application's services.
Expected application containers include:
Backend API.
Temporal Worker.
Frontend.
PostgreSQL.
Redis.
Temporal Server.
Supporting infrastructure services.
7.2 Docker Compose
Docker Compose will manage local development and multi-container deployment.
7.3 Git & GitHub
GitHub will manage:
Source code.
Version control.
Collaboration.
Project documentation.
CI/CD workflows.
7.4 CI/CD
GitHub Actions will automate:
Code quality checks.
Automated tests.
Build validation.
Docker image builds.
Deployment workflows.
7.5 Observability
The architecture should support centralized:
Application logging.
Error monitoring.
Workflow monitoring.
Infrastructure metrics.
Health checks.
Monitoring tools can be selected and finalized during infrastructure planning.
8. High-Level System Architecture
The system follows this overall processing flow:
Token Discovery
Binance Alpha API.
Binance Alpha WebSocket.
Event Queue.
↓
Token Filtering
Data Enrichment.
Market Analysis.
Risk Intelligence.
Filtering Rules Engine.
BUY Eligibility Decision.
↓
Trade Execution
BUY Request Reception.
Wallet Validation.
Trade Validation.
Binance Web3 Swap Preparation.
Secure Wallet Signing.
Transaction Broadcasting.
↓
Blockchain Monitoring
Solana RPC Monitoring.
Independent Verification.
Execution Reconciliation.
Final Verification Records.
The frontend communicates with the backend through the user-facing REST API.
The backend manages internal feature communication and Temporal workflows.
9. Architectural Principles
The following principles must guide implementation:
Feature-Based Modular Monolith: organize the backend by business features rather than technical layers alone.
Separation of Responsibilities: each feature must own its defined responsibilities.
Internal Communication: backend features communicate through explicit internal interfaces and events.
Workflow Reliability: Temporal manages long-running and recoverable processes.
Data Ownership: each feature owns its business data and database operations.
Security First: protect wallet credentials and signing operations.
Independent Verification: blockchain transaction results must be verified directly through Solana RPC.
Idempotency: prevent duplicate token evaluations, BUY executions, and transaction processing.
Failure Recovery: handle API failures, RPC failures, worker restarts, and uncertain transaction outcomes safely.
Scalability: allow individual workers and supporting infrastructure to scale as demand increases.
Maintainability: keep business logic independent from infrastructure implementation details.
Future Extensibility: design shared infrastructure and reusable components with future 7T projects in mind.
10. Important Architecture Boundaries
Binance Alpha is responsible for token discovery and relevant market information.
Binance Web3 API is responsible for swap preparation and supported transaction broadcasting.
The user's authorized Solana wallet signing mechanism is responsible for transaction signing.
Solana RPC is the independent source for blockchain verification.
Token Filtering decides BUY eligibility.
Trade Execution performs BUY transactions.
Blockchain Monitoring verifies and reconciles execution results.
Frontend does not initiate manual BUY or SELL transactions.
Users cannot modify 7T-managed trading configurations.
Redis is not the persistent source of truth.
Temporal coordinates workflows but does not replace business logic.
Private keys must not be stored in plaintext in PostgreSQL, frontend applications, or Temporal Workflow History.
11. Design Status
This document defines the proposed technology stack and high-level architecture.
The following decisions must be finalized before implementation:
Exact backend module and directory structure.
Exact frontend module and directory structure.
Internal event contracts between features.
Temporal Workflow and Activity boundaries.
Wallet signing and authorization infrastructure.
Redis queue and event-processing strategy.
Deployment topology and production infrastructure.
Security controls and operational monitoring.
No coding or implementation should begin until these architecture details have been reviewed and approved.
