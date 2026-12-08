# Stage 1 — Market Data Infrastructure


\# STAGE 1: MARKET DATA INFRASTRUCTURE\
\
\## 1. Purpose\
\
Market Data Infrastructure is responsible for collecting, validating, normalizing, storing, and delivering reliable market data to the Market Analysis layer.\
\
It provides a consistent and trusted source of historical and real-time market data for all supported trading pairs and timeframes.\
\
The infrastructure must be provider-agnostic, allowing the Market Data Provider to be replaced without modifying the Market Analysis, Trading Strategy, Decision, or Execution layers.\
\
\### Core Objectives\
\
\- Collect OHLCV market data.\
\- Support multiple trading pairs and timeframes.\
\- Validate incoming market data.\
\- Normalize data into a consistent internal format.\
\- Store historical candles.\
\- Detect missing, duplicated, stale, and invalid data.\
\- Maintain candle synchronization across timeframes.\
\- Provide reliable data access to downstream features.\
\- Handle provider failures and recovery.\
\- Support the planned transition from CoinMarketCap to Binance.\
\
\---\
\
\## 2. Market Data Provider Architecture\
\
The system must use a provider abstraction rather than directly coupling the application to a specific market data provider.\
\
\
## A: CoinMarketCap (CMC)\*\*\
\
Responsibilities:\
\
\- Provide historical OHLCV data.\
\- Provide the market data required by the trading strategy.\
* Provide Candle Close Event
\- Supply data for all supported trading pairs and timeframes, subject to actual API availability and plan limitations.\
\
\
\
### 2.2 Binance — Execution Provider

** Binance is exclusively responsible for trade execution.**

Responsibilities:

- Validate available account balance before order placement.
- Retrieve exchange trading rules and filters.
- Validate minimum notional requirements, quantity precision, and price precision.
- Retrieve the executable market price or required execution-side market information.
- Calculate valid order quantities.
- Submit Spot trading orders.
- Verify order status.
- Handle partial fills, rejected orders, and execution failures.
- Retrieve order and trade execution details.


\## 3. Supported Trading Pairs\
\
The initial supported coins are:\
\
1\. BTC\
2\. ETH\
3\. BNB\
4\. SOL\
5\. XRP\
6\. HYPE\
7\. LINK\
8\. LTC\
9\. TRX\
\
The system must maintain a configurable list of supported trading pairs.\
\
\### Pair Configuration Requirements\
\
Each supported pair must have:\
\
\- Internal asset identifier.\
\- Base asset.\
\- Quote asset.\
\- Provider-specific market identifier.\
\- Provider-specific symbol.\
\- Active/inactive status.\
\- Supported timeframe configuration.\
\
Do not assume that a symbol or trading pair is available on every provider.\
\
Before enabling a pair:\
\
\- Verify its CoinMarketCap mapping.\
\- Verify its Binance Spot trading pair.\
\- Verify the correct base and quote assets.\
\- Confirm that the required market data is available.\
\
The initial intended execution quote asset is USDT.\
\
The application must not silently substitute one market identifier for another.\
\
\---\
\
\## 4. Supported Timeframes\
\
The strategy requires four timeframes:\
\
\- 4H — 4 Hours\
\- 1H — 1 Hour\
\- 15M — 15 Minutes\
\- 5M — 5 Minutes\
\
Each timeframe must be managed independently while remaining synchronized with the same underlying trading pair.\
\
\### Candle Requirements\
\
Each candle must contain:\
\
\- Trading pair.\
\- Timeframe.\
\- Open timestamp.\
\- Close timestamp.\
\- Open price.\
\- High price.\
\- Low price.\
\- Close price.\
\- Volume.\
\- Provider identifier.\
\- Data retrieval timestamp.\
\- Candle completion status.\
\
All timestamps must be stored in UTC.\
\
The application must use a consistent timestamp convention internally.\
\
A candle must not be considered closed merely because its scheduled closing time has passed. The system must verify that the provider has supplied a complete candle or that the candle has been independently confirmed as closed.\
\
Only closed candles may be used by the strategy for indicator calculations and pattern confirmation.\
\
\---\
\
\## 5. Historical OHLCV Data Management\
\
Historical OHLCV data is required to calculate indicators, identify market structure, detect support and resistance, and evaluate strategy conditions.\
\
\### 5.1 Historical Data Collection\
\
The system must fetch sufficient historical candles for every supported pair and timeframe.\
\
Historical data requirements must account for:\
\
\- Indicator warm-up periods.\
\- Swing High and Swing Low detection.\
\- Market structure calculations.\
\- Support and resistance zone detection.\
\- RSI and EMA calculations.\
\- Strategy lookback requirements.\
\
The system must not assume that fetching a small fixed number of candles is sufficient for every analysis.\
\
The required lookback period must be configurable and derived from the actual requirements of the analysis algorithms.\
\
\### 5.2 Initial Data Synchronization\
\
When a pair is enabled:\
\
1\. Fetch the required historical candles.\
2\. Validate the returned data.\
3\. Normalize it into the internal format.\
4\. Store valid candles.\
5\. Identify missing or incomplete candles.\
6\. Complete the synchronization process.\
7\. Mark the pair and timeframe as ready only when the required data is available.\
\
The system must not allow downstream analysis to use an incomplete historical dataset without explicitly identifying the limitation.\
\
\### 5.3 Incremental Data Updates\
\
After initial synchronization, the system should fetch only the candles that are missing or newly available.\
\
It must avoid unnecessarily downloading the entire historical dataset during every update.\
\
Updates must be idempotent: processing the same candle more than once must not create duplicate records.\
\
\---\
\
\## 6. Data Validation\
\
All incoming market data must pass validation before it becomes available to Market Analysis.\
\
\### 6.1 Structural Validation\
\
Verify that:\
\
\- Required fields are present.\
\- Values have valid data types.\
\- Timestamps are valid.\
\- Prices are positive.\
\- Volume is non-negative.\
\- The trading pair and timeframe are recognized.\
\
\### 6.2 OHLCV Validation\
\
For every candle:\
\
\- High must be greater than or equal to Open.\
\- High must be greater than or equal to Close.\
\- High must be greater than or equal to Low.\
\- Low must be less than or equal to Open.\
\- Low must be less than or equal to Close.\
\- Low must be less than or equal to High.\
\- Open and Close must be positive.\
\- Volume must be non-negative.\
\
Invalid candles must be rejected or quarantined. They must never silently enter the trusted dataset.\
\
\### 6.3 Timestamp Validation\
\
Verify that:\
\
\- Open timestamp is earlier than close timestamp.\
\- Candle timestamps follow the expected timeframe boundaries.\
\- Candles do not overlap incorrectly.\
\- Duplicate timestamps are detected.\
\- Future-dated candles are rejected.\
\- Candle ordering is correct.\
\
\### 6.4 Data Freshness\
\
The system must identify:\
\
\- Fresh data.\
\- Delayed data.\
\- Stale data.\
\- Missing data.\
\
A stale candle must not be treated as a current market condition.\
\
Freshness thresholds must be configurable and appropriate to each timeframe and provider.\
\
\### 6.5 Duplicate Detection\
\
A candle must be uniquely identified by:\
\
\- Trading pair.\
\- Timeframe.\
\- Candle open timestamp.\
\
Repeated delivery of the same candle must update or confirm the existing record rather than create another record.\
\
If the provider returns conflicting values for an already stored candle, the system must detect and log the conflict.\
\
\---\
\
\## 7. Data Normalization\
\
All provider responses must be converted into one standardized internal format.\
\
Market Analysis must never need to know whether the data came from CoinMarketCap or Binance.\
\
Normalization includes:\
\
\- Symbol mapping.\
\- Timestamp normalization to UTC.\
\- Numeric precision normalization.\
\- OHLCV field mapping.\
\- Timeframe normalization.\
\- Candle completion status.\
\- Provider metadata.\
\
The normalized format must preserve the original provider information needed for auditing and debugging.\
\
Do not round prices or volumes in a way that changes the underlying market data.\
\
Exchange-specific execution precision must be handled separately by the Execution layer using Binance exchange filters.\
\
\---\
\
\## 8. Candle Storage\
\
The system must persist validated and normalized historical candles in PostgreSQL.\
\
\### Storage Requirements\
\
The candle storage design must support:\
\
\- Multiple trading pairs.\
\- Multiple timeframes.\
\- Large historical datasets.\
\- Efficient chronological queries.\
\- Efficient retrieval of the latest candles.\
\- Idempotent inserts and updates.\
\- Historical data auditing.\
\
\### Recommended Candle Identity\
\
The logical unique key should be:\
\
\`(trading_pair_id, timeframe, open_time)\`\
\
The database must enforce uniqueness for this combination.\
\
\### Data Metadata\
\
Where useful, store:\
\
\- Provider name.\
\- Provider market identifier.\
\- Data retrieval timestamp.\
\- Candle close timestamp.\
\- Candle completion status.\
\- Validation status.\
\- Created timestamp.\
\- Updated timestamp.\
\
The database design should allow future provider migration without requiring the historical candle schema to be redesigned.\
\
\---\
\
\## 9. Multi-Timeframe Synchronization\
\
The four timeframes must represent a consistent market-data snapshot.\
\
For each trading pair, the system must track the latest valid closed candle for:\
\
\- 4H\
\- 1H\
\- 15M\
\- 5M\
\
\### Synchronization Rules\
\
\- Never use an incomplete candle for strategy evaluation.\
\- Never assume that all timeframes close at the same moment.\
\- Track the closing timestamp of every timeframe independently.\
\- Detect missing candles in each timeframe.\
\- Detect delayed updates.\
\- Prevent strategy evaluation using stale higher-timeframe data.\
\- Make the data snapshot used for each strategy evaluation identifiable.\
\
If a required timeframe is missing, invalid, or stale, the system must mark the data snapshot as incomplete.\
\
It must not interpret missing market data as a NO_TRADE decision.\
\
The strategy must receive an explicit data availability status.\
\
\---\
\
\## 10. Data Delivery to Market Analysis\
\
Market Data Infrastructure must expose standardized data access operations to the Market Analysis feature.\
\
The Market Analysis layer should be able to request:\
\
\- Latest closed candle.\
\- Historical candles for a pair and timeframe.\
\- A specified number of recent candles.\
\- Candles within a specified time range.\
\- Data availability status.\
\- Latest synchronized market-data snapshot.\
\
The response must include enough metadata to identify:\
\
\- Trading pair.\
\- Timeframe.\
\- Candle range.\
\- Latest candle timestamp.\
\- Data provider.\
\- Data completeness.\
\- Data freshness.\
\
Market Analysis must consume normalized data only.\
\
It must not directly call CoinMarketCap or Binance market data APIs.\
\
\---\
\
\## 11. Provider Failure and Recovery\
\
The infrastructure must handle market data provider failures safely.\
\
\### Failure Scenarios\
\
\- API timeout.\
\- Network interruption.\
\- API rate limit.\
\- Invalid API response.\
\- Missing candles.\
\- Delayed data.\
\- Provider service outage.\
\- WebSocket disconnection (for the future Binance market data adapter).\
\- Authentication or API configuration failure.\
\
\### Recovery Rules\
\
\- Retry transient failures with controlled exponential backoff.\
\- Respect provider rate limits.\
\- Avoid uncontrolled retry loops.\
\- Log every significant failure.\
\- Track provider health.\
\- Preserve previously validated historical data.\
\- Re-fetch missing candles after recovery.\
\- Do not mark a pair as ready until its required data is available.\
\
One pair's data failure must not automatically prevent the other eight pairs from being processed.\
\
Each pair and timeframe must have an independently identifiable data status.\
\
A failed data collection must be recorded as a data failure, not as NO_TRADE.\
\
\---\
\
\## 12. Data Quality Status\
\
Every pair/timeframe combination must have a clear data quality status.\
\
Recommended statuses:\
\
\- \`INITIALIZING\`\
\- \`READY\`\
\- \`INCOMPLETE\`\
\- \`STALE\`\
\- \`INVALID\`\
\- \`UNAVAILABLE\`\
\- \`RECOVERING\`\
\
These statuses must be used consistently across data collection, validation, synchronization, and downstream delivery.\
\
The status must communicate whether the data is safe to use for analysis.\
\
Only data marked \`READY\` should be considered eligible for normal strategy evaluation.\
\
\---\
\
\## 13. Configuration Management\
\
The following must be configurable without changing the core market data logic:\
\
\- Active market data provider.\
\- Supported trading pairs.\
\- Supported timeframes.\
\- Historical lookback requirements.\
\- Data freshness thresholds.\
\- API request limits.\
\- Retry policies.\
\- Synchronization rules.\
\- Provider-specific symbol mappings.\
\
\
\
\## 14. Logging and Observability\
\
The infrastructure must produce structured logs and useful operational metrics.\
\
\### Logging\
\
Record:\
\
\- Data collection started/completed.\
\- Pair and timeframe.\
\- Number of candles fetched.\
\- Number of candles accepted/rejected.\
\- Missing candles.\
\- Duplicate candles.\
\- Stale data detection.\
\- Provider errors.\
\- Recovery attempts.\
\- Synchronization results.\
\
\### Metrics\
\
Monitor:\
\
\- API request count.\
\- API error count.\
\- API latency.\
\- Rate-limit events.\
\- Data collection duration.\
\- Latest candle age.\
\- Missing candle count.\
\- Invalid candle count.\
\- Data synchronization status.\
\- Provider availability.\
\
Sensitive API credentials must never appear in logs.\
\
\---\
\
\## 15. Temporal Integration\
\
Temporal is responsible for orchestrating reliable market data operations.\
\
External API calls and database operations must be performed inside Temporal Activities, not directly inside Workflow code.\
\
\### Responsibilities\
\
\- Schedule or trigger market data collection.\
\- Coordinate historical synchronization.\
\- Coordinate incremental updates.\
\- Retry recoverable failures.\
\- Track execution state.\
\- Recover interrupted operations.\
\- Prevent duplicate processing.\
\- Coordinate data readiness before downstream analysis.\
\
Workflow logic must remain deterministic.\
\
External API calls, database access, and other side effects must be implemented in Activities.\
\
Market data collection failures must be distinguishable from successful collection with zero new candles.\
\
Temporal must not trigger trading analysis using a dataset that has not passed the required data readiness checks.\
\
\---\
\
\## 16. Architecture Boundaries\
\
Market Data Infrastructure is responsible for:\
\
\- Collecting market data.\
\- Validating market data.\
\- Normalizing market data.\
\- Storing historical OHLCV data.\
\- Maintaining data freshness and completeness.\
\- Delivering trusted data to Market Analysis.\
\
It is NOT responsible for:\
\
\- Calculating RSI or EMA.\
\- Detecting market trends.\
\- Identifying support and resistance.\
\- Detecting Hammer or Bullish Engulfing patterns.\
\- Evaluating trading strategy rules.\
\- Deciding BUY or NO_TRADE.\
\- Calculating trade risk.\
\- Allocating capital.\
\- Placing Binance orders.\
\- Managing open positions.\
\
These responsibilities belong to their respective later stages.\
\
\---\
\
\## 17. Stage 1 Completion Criteria\
\
Stage 1 is complete when:\
\
1\. The market data provider abstraction is implemented.\
2\. CoinMarketCap is the active market data provider during the Hackathon.\
3\. The nine supported coins have verified market mappings.\
4\. All four required timeframes are supported where the provider API permits.\
5\. Historical OHLCV data can be collected and stored.\
6\. Incoming candles pass structural and OHLCV validation.\
7\. Data is normalized into a provider-independent format.\
8\. Duplicate candles are prevented.\
9\. Missing and stale candles are detected.\
10\. Multi-timeframe data completeness can be checked.\
11\. Market Analysis can access normalized historical candles without calling provider APIs directly.\
12\. Provider failures are handled safely.\
13\. Temporal orchestrates the required data collection operations.\
14\. Binance execution remains independent of the market data provider.\
15\. The architecture supports replacing CoinMarketCap with Binance after the Hackathon without rewriting downstream features.\
\
\---\
\

# STAGE 2: MARKET ANALYSIS

## 1. Purpose

Market Analysis is responsible for analyzing validated OHLCV market data and converting it into structured technical information that the Trading Strategy Engine can evaluate.

It identifies indicators, market structure, trends, support and resistance zones, and relevant candlestick patterns.

**Market Analysis describes what is happening in the market. It does not make trading decisions.**

## 2. Input Data

Market Analysis receives normalized and validated OHLCV candles from Stage 1.

Supported timeframes:

- 4H
- 1H
- 15M
- 5M

Supported trading pairs:

- BTC
- ETH
- BNB
- SOL
- XRP
- HYPE
- LINK
- LTC
- TRX

Only closed candles may be used for confirmed analysis.

If required data is missing, invalid, or stale, the analysis must report its data status instead of producing misleading results.

## 3. Technical Indicators

Calculate the following indicators:

### EMA (Exponential Moving Average)

- EMA 9
- EMA 21

Purpose:
- Identify short-term price direction.
- Compare short-term and longer-term momentum.
- Provide trend information to the Strategy Engine.

### RSI (Relative Strength Index)

- RSI Period: 14

Purpose:
- Measure price momentum.
- Identify oversold and overbought conditions.
- Provide RSI values and direction for strategy evaluation.

Indicator calculations must use consistent formulas and closed-candle data.

## 4. Market Structure Analysis

Identify and track confirmed:

- Swing Highs.
- Swing Lows.
- Higher Highs (HH).
- Higher Lows (HL).
- Lower Highs (LH).
- Lower Lows (LL).

### Swing Detection Rules

**Swing High:**
A candle whose high is higher than the highs of the two candles before it and the two candles after it.

**Swing Low:**
A candle whose low is lower than the lows of the two candles before it and the two candles after it.

A swing point can only be confirmed after the two candles following it have closed.

The system must retain previously confirmed swing points for comparison.

### Structure Information

Provide:

- Latest confirmed Swing High.
- Latest confirmed Swing Low.
- Previous Swing High.
- Previous Swing Low.
- Current structure classification: Bullish, Bearish, or Undefined.

Market structure classification must be based on confirmed swing points, not assumptions from individual candles.

## 5. Trend Analysis

Analyze trend information independently for each timeframe.

Use:

- EMA 9.
- EMA 21.
- RSI 14.
- Confirmed market structure.

Provide structured information indicating:

- EMA relationship.
- RSI value and direction.
- Market structure direction.
- Overall trend classification: Bullish, Bearish, or Neutral.

Trend Analysis provides measurements and classification only. The Trading Strategy Engine determines whether the trend satisfies its trading rules.

## 6. Support and Resistance Analysis

Identify important support and resistance zones using confirmed Swing Lows and Swing Highs.

### Support Zones

- Identify confirmed Swing Lows.
- Cluster nearby Swing Lows.
- Identify zones with at least two separate price reactions.
- Calculate Zone High and Zone Low.
- Record reaction count and relevant timestamps.

### Resistance Zones

- Identify confirmed Swing Highs.
- Cluster nearby Swing Highs.
- Identify zones with at least two separate price reactions.
- Calculate Zone High and Zone Low.
- Record reaction count and relevant timestamps.

### Initial Configuration

Use the following initial support-zone clustering tolerance:

- Maximum price difference: 0.25%.

The tolerance must be configurable.

Zone boundaries must be calculated consistently from the relevant reaction price ranges.

Market Analysis identifies and describes the zones. The Trading Strategy Engine determines whether a zone qualifies for a trading setup.

## 7. Candlestick Pattern Detection

Initially support only these two bullish patterns:

### Hammer

Conditions:

- Lower wick is at least 2 times the body.
- Upper wick is no larger than the body.
- Body is no more than 35% of the candle range.
- Close is within the top 40% of the candle range.

### Bullish Engulfing

Conditions:

- Previous candle is bearish.
- Current candle is bullish.
- Current candle body covers the previous candle body.
- Current candle closes above the previous candle open.

Pattern detection must use closed candles.

The analysis output must include:

- Pattern name.
- Trading pair.
- Timeframe.
- Candle timestamp.
- Pattern confirmation status.

The Strategy Engine will determine whether the pattern occurred in a valid support area and whether it qualifies for entry confirmation.

## 8. Analysis Scoring

Provide a structured analysis score for each pair and timeframe based on relevant technical evidence.

The score may consider:

- EMA relationship.
- RSI condition.
- Market structure.
- Trend direction.
- Support and resistance information.
- Detected candlestick patterns.

The scoring system must be configurable and consistent.

**Important:** Analysis Score is not the same as Strategy Qualification or Trade Priority.

- Analysis Score describes the strength of the technical evidence.
- Strategy Qualification determines whether the defined strategy rules are satisfied.
- Trade Priority ranks qualified opportunities before execution.

Do not combine these three concepts into one score.

## 9. Analysis Output

For each trading pair, provide structured analysis results containing:

- Trading pair.
- Timeframe.
- Latest analyzed candle timestamp.
- EMA 9.
- EMA 21.
- RSI 14.
- Confirmed Swing Highs and Swing Lows.
- Market structure classification.
- Trend classification.
- Support zones.
- Resistance zones.
- Detected candlestick patterns.
- Analysis score.
- Data quality status.

Every result must be traceable to the candles used to calculate it.

## 10. Failure Handling

- Do not analyze incomplete or invalid candles.
- Do not confirm swing points before the required following candles have closed.
- Do not reuse stale indicator values as current values.
- Do not silently ignore calculation failures.
- Record analysis errors for the affected pair and timeframe.
- A failure in one pair must not automatically stop analysis of the other pairs.
- Missing analysis must never be interpreted as a valid NO_TRADE decision.

## 11. Architecture Boundaries

Market Analysis is responsible for:

- Technical indicator calculations.
- Swing detection.
- Market structure identification.
- Trend analysis.
- Support and resistance detection.
- Candlestick pattern detection.
- Analysis scoring.
- Structured analysis output.

Market Analysis is NOT responsible for:

- Fetching market data directly from CMC or Binance.
- Making BUY or NO_TRADE decisions.
- Evaluating the complete multi-timeframe trading strategy.
- Ranking trade opportunities.
- Allocating capital.
- Calculating final trade risk.
- Placing Binance orders.
- Managing open positions.

These responsibilities belong to their respective stages.

## 12. Completion Criteria

Stage 2 is complete when:

1. EMA 9, EMA 21, and RSI 14 are calculated correctly.
2. Confirmed Swing Highs and Swing Lows are identified.
3. HH, HL, LH, and LL are classified correctly.
4. Trend information is produced for all required timeframes.
5. Support and resistance zones are identified.
6. Hammer and Bullish Engulfing patterns are detected.
7. Analysis scores are generated consistently.
8. Results are structured and available to the Trading Strategy Engine.
9. Analysis uses only validated market data and closed candles.

## FINAL DESIGN PRINCIPLE

Market Analysis converts raw market data into reliable technical information.

It must remain independent of the market data provider and must never make trading decisions.


# STAGE 3: TRADING STRATEGY ENGINE

## 1. Purpose

The Trading Strategy Engine evaluates market analysis results against predefined multi-timeframe trading rules to identify valid BUY opportunities.

It determines whether a trading pair satisfies the required conditions for a potential trade.

The engine must produce one of two strategy outcomes:

- `QUALIFIED`
- `NOT_QUALIFIED`

A qualified setup is not automatically an approved trade. Final risk validation, capital allocation, and BUY/NO_TRADE decisions belong to Stage 4.

## 2. Strategy Timeframes

The strategy uses four timeframes:

- **4H:** Bullish Trend Filter.
- **1H:** Pullback and Support Setup.
- **15M:** Bullish Reversal Confirmation.
- **5M:** Entry Confirmation.

All conditions must be evaluated using confirmed, closed candles.

The engine must evaluate each trading pair independently.

## 3. 4H — Bullish Trend Filter

Purpose: Confirm that the higher timeframe supports a bullish trading setup.

All conditions must be satisfied:

1. EMA 9 > EMA 21.
2. RSI 14 > 50.
3. Bullish Market Structure:
   - Higher High (HH).
   - Higher Low (HL).

If any condition fails, the setup is `NOT_QUALIFIED`.

## 4. 1H — Pullback and Support Setup

Purpose: Identify a valid price pullback toward an established support zone without invalidating the 4H bullish trend.

### A. Support Zone Detection

- Use confirmed 1H Swing Lows.
- Cluster nearby Swing Lows.
- Require at least two separate support reactions.
- Identify Zone High and Zone Low.
- Initial clustering tolerance: 0.25%.

### B. Separate Support Reactions

A reaction counts as a separate reaction only when:

1. Price first leaves the support zone.
2. Price moves away by at least the greater of:
   - 0.5%.
   - One median hourly candle range.
3. Price subsequently returns to the support zone.

Consecutive touches without sufficient movement away do not count as separate reactions.

### C. RSI Recovery

All conditions must be satisfied:

- RSI 14 reached 30 or below at least once within the last 12 closed 1H candles.
- RSI subsequently crossed back above 30.
- Current RSI is between 30 and 50.
- Current RSI is higher than the previous closed candle's RSI.

### D. EMA Condition

- EMA 9 must not be below EMA 21 with strengthening bearish momentum.
- If EMA 9 is clearly below EMA 21, reject the setup.

The definition of strengthening bearish momentum and clearly below must use explicit, configurable numerical rules rather than subjective interpretation.

## 5. 15M — Bullish Reversal Confirmation

Purpose: Confirm bullish reversal behavior at or near the identified support zone.

Only two patterns are supported initially.

### A. Hammer

All conditions must be satisfied:

- Lower wick ≥ 2 × body.
- Upper wick ≤ body.
- Body ≤ 35% of candle range.
- Close is within the top 40% of candle range.
- Candle forms inside or near the support zone.

### B. Bullish Engulfing

All conditions must be satisfied:

- Previous candle is bearish.
- Current candle is bullish.
- Current candle body covers the previous candle body.
- Current candle closes above the previous candle open.
- Pattern forms at the support zone.

### C. Confirmation Breakout

1. The 15M reversal candle must close.
2. Record its high as the confirmation high.
3. Wait for a closed 5M candle.
4. The 5M candle must close above the confirmation high.

A wick above the confirmation high is insufficient.

The confirmation must remain associated with the specific 15M reversal candle that generated it.

## 6. 5M — Entry Conditions

Purpose: Confirm a valid entry opportunity.

All conditions must be satisfied:

1. The 4H trend filter passes.
2. The 1H pullback and support setup passes.
3. The 15M reversal confirmation passes.
4. A 5M candle closes above the 15M confirmation high.
5. Current executable price is not too far from the planned entry.
6. Risk-to-Reward ratio is at least 1:2.
7. Stage 4 Risk Engine approval is required before an actual BUY decision.

The entry calculation must account for the actual executable Binance price, not only the historical candle close.

The maximum acceptable distance from the planned entry must be explicitly configured.

## 7. Stop Loss Calculation

Stop Loss must be placed below the relevant setup invalidation point.

Formula:

`SL = SwingLow - Buffer`

Where:

`Buffer = max(2 × TickSize, 0.1% × EntryPrice)`

The relevant Swing Low must be selected from:

- Confirmed 5M Swing Low.
- Relevant 15M setup low.

Choose the level that best represents the invalidation of the trading setup.

The final price must respect Binance price filters during execution.

## 8. Take Profit Calculation

Take Profit must be based on the nearest relevant resistance above the planned entry.

Rules:

1. Identify confirmed 1H Swing Highs above entry.
2. Cluster relevant Swing Highs into resistance zones.
3. Select the nearest valid resistance zone as the TP candidate.
4. Calculate the potential reward and risk.
5. Reject the setup if the resulting R:R is below 1:2.

Formula:

`Risk = Entry - SL`

`Reward = TP - Entry`

`R:R = Reward / Risk`

A setup must not qualify if the required minimum R:R is not achieved.

## 9. Strategy Evaluation Flow

Evaluate the strategy in this order:

1. Validate required market data.
2. Evaluate the 4H bullish trend filter.
3. Evaluate the 1H pullback and support setup.
4. Detect and confirm the 15M bullish reversal.
5. Wait for the 5M breakout confirmation.
6. Calculate planned Entry, SL, and TP.
7. Validate the minimum 1:2 R:R.
8. Produce the strategy qualification result.

If an earlier required condition fails, the engine must not treat later conditions as a valid complete setup.

## 10. Strategy Output

For every evaluated trading pair, produce a structured result containing:

- Trading pair.
- Evaluation timestamp.
- Strategy status: `QUALIFIED` or `NOT_QUALIFIED`.
- Failed conditions, if any.
- 4H trend result.
- 1H support setup result.
- 15M reversal pattern and confirmation result.
- 5M breakout confirmation result.
- Planned entry price.
- Stop Loss price.
- Take Profit price.
- Calculated Risk-to-Reward ratio.
- Relevant candle timestamps.
- Strategy rule/version identifier.

The result must be traceable to the analysis data and rules used during evaluation.

## 11. Invalidation and Expiration

A setup must be invalidated when its required conditions are no longer valid.

Examples:

- The 4H bullish trend filter fails.
- Price invalidates the relevant 1H support setup.
- The 15M confirmation becomes invalid.
- The 5M confirmation expires before execution.
- The planned entry becomes too far from the executable market price.
- The minimum R:R condition is no longer satisfied.

Confirmation expiration and maximum entry distance must be configurable.

The engine must not execute an old confirmation as though it were a fresh opportunity.

## 12. Architecture Boundaries

The Trading Strategy Engine is responsible for:

- Evaluating multi-timeframe strategy rules.
- Checking setup qualification.
- Tracking confirmation and invalidation.
- Calculating planned Entry, SL, TP, and R:R.
- Producing structured strategy results.

It is NOT responsible for:

- Fetching market data directly.
- Calculating technical indicators independently of Market Analysis.
- Making final capital allocation decisions.
- Approving account-level trading risk.
- Placing Binance orders.
- Managing open positions.

These responsibilities belong to their respective stages.

## 13. Completion Criteria

Stage 3 is complete when:

1. All four timeframe rule groups are implemented.
2. Conditions are evaluated in the correct order.
3. Only closed candles are used for confirmation.
4. Support and reversal confirmations are linked correctly.
5. Entry, SL, TP, and R:R calculations are consistent.
6. Invalid and expired setups are rejected.
7. Every result explains why a setup qualified or failed.
8. The engine produces structured results for Stage 4.

## FINAL DESIGN PRINCIPLE

The Trading Strategy Engine must execute predefined rules consistently and deterministically.

It identifies qualified trading setups; it does not independently decide how much capital to risk or execute trades.


# STAGE 4: TRADE DECISION ENGINE

## 1. Purpose

The Trade Decision Engine evaluates qualified trading opportunities from Stage 3 and determines whether they are eligible for execution.

It is responsible for opportunity evaluation, prioritization, risk validation, capital allocation, and the final trading decision.

The engine must produce one of two outcomes:

- `BUY`
- `NO_TRADE`

A `BUY` decision means the opportunity has passed the required strategy, risk, and capital checks. It does not mean the order has already been executed.

## 2. Input Data

The Decision Engine receives:

- Strategy qualification results from Stage 3.
- Planned Entry, Stop Loss, and Take Profit.
- Risk-to-Reward ratio.
- Current account balance from Binance.
- Existing open positions.
- Pending orders.
- User trading configuration and risk limits.
- Binance execution constraints relevant to trade eligibility.

Only `QUALIFIED` opportunities may proceed to trade evaluation.

## 3. Trade Opportunity Evaluation

Evaluate each qualified opportunity using:

- Strategy validity.
- Entry price validity.
- Stop Loss validity.
- Take Profit validity.
- Minimum Risk-to-Reward requirement.
- Current executable market price.
- Maximum acceptable entry deviation.
- Available account capital.
- Existing positions and pending orders.
- Exchange trading restrictions.

Reject opportunities that fail mandatory requirements.

## 4. Trade Prioritization & Ranking

When multiple opportunities qualify, rank them before allocating capital.

Prioritization may consider:

- Strategy quality.
- Risk-to-Reward ratio.
- Entry distance from the planned price.
- Support and resistance quality.
- Confirmation strength.
- Setup freshness.

The ranking algorithm must be deterministic and configurable.

A higher-ranked opportunity receives priority, but ranking must never override mandatory risk rules.

## 5. Risk Management

Before approving a trade, validate:

- Maximum risk per trade.
- Maximum total account exposure.
- Maximum number of simultaneous open positions.
- Available capital.
- Stop Loss distance.
- Minimum Risk-to-Reward ratio.
- Existing exposure to the same trading pair.

All risk limits must be configurable.

### Position Risk Calculation

`Risk Amount = Account Equity × Risk Percentage`

`Position Quantity = Risk Amount / (Entry Price - Stop Loss Price)`

The calculated quantity must subsequently be adjusted for available capital, fees, and Binance exchange filters.

The system must never increase risk beyond the configured limit simply to meet the minimum order size.

## 6. Capital Allocation

Allocate available trading capital to qualified opportunities according to their priority and risk limits.

Rules:

- Never allocate more than the available balance.
- Reserve sufficient funds for estimated trading fees.
- Account for existing open positions and pending orders.
- Prevent multiple opportunities from spending the same available capital.
- Respect the minimum intended trade amount of 5 USDT, subject to Binance's actual minimum notional requirements.
- Reject trades that cannot satisfy both risk limits and exchange requirements.

Capital allocation must be centralized to prevent balance conflicts when processing multiple trading pairs.

## 7. Centralized Decision

After evaluating and ranking all qualified opportunities:

1. Remove opportunities that fail mandatory checks.
2. Rank the remaining opportunities.
3. Allocate available capital according to priority.
4. Validate final risk and capital constraints.
5. Produce the final decision for each opportunity.

### BUY

Approve an opportunity for execution when all mandatory conditions pass.

### NO_TRADE

Reject an opportunity when:

- Strategy qualification fails.
- Risk limits are exceeded.
- Insufficient capital is available.
- Entry price has moved beyond the permitted distance.
- Minimum R:R is no longer satisfied.
- Binance trading constraints cannot be satisfied.
- Another position or pending order creates a prohibited exposure.

A temporary data or system failure must be recorded as an evaluation failure, not falsely represented as a normal market-based `NO_TRADE` decision.

## 8. Decision Output

For each evaluated opportunity, produce:

- Trading pair.
- Decision: `BUY` or `NO_TRADE`.
- Decision reason.
- Priority rank, if applicable.
- Approved entry price.
- Approved Stop Loss.
- Approved Take Profit.
- Approved position quantity.
- Allocated capital.
- Estimated risk amount.
- Estimated fees.
- Risk-to-Reward ratio.
- Strategy result reference.
- Decision timestamp.
- Decision rule/version identifier.

Every decision must be traceable to its input data and applicable risk rules.

## 9. Safety and Consistency

- Never approve an unqualified strategy setup.
- Never exceed configured risk limits.
- Never allocate the same capital to multiple trades.
- Account for pending orders before allocating funds.
- Prevent duplicate decisions from creating duplicate execution requests.
- Revalidate time-sensitive prices and account constraints before execution.
- Do not silently approve a trade when required information is unavailable.

Decision processing must be safe when multiple opportunities are evaluated during the same trading cycle.

## 10. Architecture Boundaries

The Decision Engine is responsible for:

- Evaluating qualified opportunities.
- Ranking opportunities.
- Applying risk limits.
- Allocating capital.
- Producing BUY or NO_TRADE decisions.

It is NOT responsible for:

- Fetching market data directly from CMC.
- Calculating technical indicators.
- Evaluating the detailed multi-timeframe strategy.
- Placing Binance orders.
- Verifying actual order fills.
- Managing open positions after execution.

These responsibilities belong to their respective stages.

## 11. Completion Criteria

Stage 4 is complete when:

1. Only qualified opportunities enter decision evaluation.
2. Opportunities are evaluated consistently.
3. Ranking is deterministic.
4. Risk limits are enforced.
5. Capital allocation is centralized.
6. Available balance, open positions, and pending orders are considered.
7. BUY and NO_TRADE decisions are generated with clear reasons.
8. Duplicate capital allocation and duplicate execution requests are prevented.
9. Structured decisions are available to Stage 5.

## FINAL DESIGN PRINCIPLE

The Trade Decision Engine determines which qualified opportunities are safe and eligible to execute.

Strategy qualification alone is never sufficient to approve a trade. Every BUY decision must pass risk management and capital allocation.


# STAGE 5: TRADE EXECUTION

## 1. Purpose

Trade Execution is responsible for converting approved `BUY` decisions from Stage 4 into actual Binance Spot orders.

It validates execution requirements, calculates valid order quantities, submits orders, verifies execution results, and records the outcome.

Binance is the exclusive Trade Execution Provider.

During the Hackathon, CoinMarketCap remains the Market Data Provider. Binance must only be used for execution-related operations and the exchange information required to execute trades safely.

## 2. Input Data

Trade Execution receives:

- Approved `BUY` decision from Stage 4.
- Trading pair.
- Approved entry price.
- Stop Loss price.
- Take Profit price.
- Approved position quantity or allocated capital.
- Risk amount.
- Decision reference.
- User's Binance account connection.
- User's Binance API credentials.

Only approved and valid BUY decisions may enter execution.

## 3. Execution Prioritization

When multiple BUY decisions are approved:

- Process them according to the priority assigned by Stage 4.
- Respect centralized capital allocation.
- Avoid simultaneous orders that could spend the same balance.
- Ensure one execution request is processed only once.

During the initial implementation, order execution should be sequential to simplify balance management and prevent conflicting orders.

## 4. Pre-Execution Validation

Before submitting an order, revalidate the following:

### A. Account Validation

- Verify Binance API connectivity.
- Verify that the API credentials are valid.
- Confirm that Spot trading permissions are enabled.
- Retrieve the latest available account balance.
- Confirm sufficient available USDT balance.

Never expose API secrets in logs or execution responses.

### B. Trading Pair Validation

- Confirm that the trading pair exists on Binance Spot.
- Confirm that the pair is currently tradable.
- Verify that trading is not restricted or suspended.

### C. Exchange Filter Validation

Retrieve and validate the applicable Binance trading filters, including:

- `PRICE_FILTER`
- `LOT_SIZE`
- `MIN_NOTIONAL` or `NOTIONAL`, where applicable.
- Any other applicable order restrictions.

Validate:

- Minimum quantity.
- Maximum quantity.
- Quantity step size.
- Minimum notional value.
- Price tick size.

Do not assume that all trading pairs have identical filters.

### D. Price Validation

The approved entry price originated from the strategy and decision process.

Before execution:

- Retrieve the current executable Binance market price or quote.
- Compare it with the approved planned entry.
- Calculate entry price deviation.
- Reject the order if the deviation exceeds the configured maximum.
- Recalculate quantity and R:R when required.

Because CMC supplies market data during the Hackathon, CMC prices must not be treated as guaranteed Binance execution prices.

## 5. Order Quantity Calculation

Calculate the final order quantity using:

- Approved capital allocation.
- Current available USDT balance.
- Current executable Binance price.
- Applicable trading fees.
- Binance quantity precision.
- Binance step size.
- Minimum notional requirements.

The final quantity must be rounded according to Binance exchange filters.

The system must never increase the approved risk or capital allocation simply to satisfy an exchange minimum.

If the calculated quantity cannot satisfy Binance requirements safely, reject the order.

The initial intended minimum trade amount is 5 USDT, subject to Binance's actual trading filters.

## 6. Binance Order Execution

The initial execution mode is Binance Spot market BUY orders.

Before submission:

1. Validate the execution request.
2. Confirm the order has not already been submitted.
3. Confirm sufficient available balance.
4. Validate final quantity.
5. Validate current executable price and permitted slippage.
6. Generate a unique client order identifier.
7. Submit the order through Binance Spot API.

The system must use the user's own Binance account and authorized API credentials.

Never use leverage, margin, or futures trading.

## 7. Order Status Verification

After submitting an order, retrieve and verify its actual Binance status.

Handle the following outcomes:

- `NEW`
- `PARTIALLY_FILLED`
- `FILLED`
- `CANCELED`
- `REJECTED`
- `EXPIRED`

The system must distinguish between an order being accepted and an order being fully executed.

### Partial Fills

If an order is partially filled:

- Record the executed quantity.
- Record the remaining quantity.
- Record the average execution price.
- Record the actual fees.
- Apply the configured partial-fill handling policy.

Never assume the entire requested quantity was executed.

### Unknown Order Status

If the API times out or the response is ambiguous:

- Do not immediately submit another order.
- Query Binance using the original client order identifier.
- Reconcile the actual order status.
- Retry submission only when it is safe to establish that the original order was not accepted.

Prevent duplicate orders at all costs.

## 8. Execution Result Management

Record the final execution outcome.

Required information:

- User ID.
- Trading pair.
- Binance order ID.
- Client order ID.
- Requested quantity.
- Executed quantity.
- Average execution price.
- Actual fees.
- Execution status.
- Order creation timestamp.
- Order completion timestamp.
- Failure or rejection reason, if applicable.
- Related Stage 4 decision reference.

Execution results must be stored persistently in PostgreSQL.

Sensitive API credentials must never be included in execution records or logs.

## 9. Failure Handling

Handle:

- Invalid API credentials.
- Insufficient balance.
- Trading pair restrictions.
- Exchange filter violations.
- Price movement beyond permitted limits.
- API rate limits.
- Network timeouts.
- Binance service errors.
- Rejected orders.
- Partial fills.
- Unknown order status.

Use controlled retries for recoverable failures.

Never retry an order submission blindly.

If an execution cannot be safely reconciled, mark it for recovery and prevent another order from being submitted for the same decision until its status is known.

A failure in one trading pair must not automatically prevent unrelated approved opportunities from being processed, unless shared account safety or capital uncertainty requires execution to pause.

## 10. Execution Output

Produce a structured execution result containing:

- Decision reference.
- Trading pair.
- Execution status.
- Binance order ID.
- Client order ID.
- Requested quantity.
- Executed quantity.
- Average execution price.
- Actual fees.
- Remaining quantity.
- Execution timestamp.
- Failure reason, if applicable.

Recommended internal execution statuses:

- `PENDING`
- `SUBMITTED`
- `PARTIALLY_FILLED`
- `FILLED`
- `CANCELED`
- `REJECTED`
- `FAILED`
- `RECONCILIATION_REQUIRED`

Only actual executed quantities may be treated as opened positions.

## 11. Position Handoff

After execution:

- Create or update the position record using the actual executed quantity.
- Use the actual average execution price.
- Record the actual fees.
- Preserve the approved Stop Loss and Take Profit references.
- Send the execution result to Stage 6 for Position Management.

A rejected or completely unfilled order must not create an active position.

A partially filled order must create or update a position using only its executed quantity.

## 12. Architecture Boundaries

Trade Execution is responsible for:

- Binance account validation.
- Exchange filter validation.
- Executable price validation.
- Final order quantity calculation.
- Binance Spot order submission.
- Order status verification.
- Partial-fill handling.
- Execution result persistence.
- Position handoff.

It is NOT responsible for:

- Collecting strategy market data from CMC.
- Calculating technical indicators.
- Evaluating trading strategy rules.
- Making BUY or NO_TRADE decisions.
- Ranking trading opportunities.
- Allocating trading capital independently.
- Managing the ongoing lifecycle of open positions.

These responsibilities belong to their respective stages.

## 13. Completion Criteria

Stage 5 is complete when:

1. Only approved BUY decisions can be executed.
2. Binance Spot account connectivity is validated.
3. Trading pairs and exchange filters are verified.
4. Current executable prices are checked.
5. Order quantities respect balance, fees, and exchange filters.
6. Duplicate order submissions are prevented.
7. Binance orders are submitted correctly.
8. Order statuses are verified.
9. Partial fills and failures are handled safely.
10. Execution results are persisted.
11. Actual executed quantities are handed over to Stage 6.

## FINAL DESIGN PRINCIPLE

Trade Execution must execute approved decisions accurately and safely.

An order submission is not proof of execution. Only Binance-confirmed execution results can establish an actual position.


# STAGE 6: POSITION MANAGEMENT

## 1. Purpose

Position Management is responsible for managing the complete lifecycle of an opened trading position after a Binance order has been executed.

It monitors open positions, manages Stop Loss and Take Profit, tracks position performance, handles exit orders, and ensures that the application's position records remain consistent with Binance.

Its primary objective is to protect trading capital and manage open positions according to the approved trade plan.

## 2. Input Data

Position Management receives:

- Confirmed execution results from Stage 5.
- Actual executed quantity.
- Average execution price.
- Actual trading fees.
- Approved Stop Loss.
- Approved Take Profit.
- Trading pair.
- Binance order and trade identifiers.
- User trading configuration.
- Current Binance account and position information.

Only actual executed quantities may be registered as open positions.

## 3. Position Creation

After a BUY order is filled:

1. Receive the confirmed execution result.
2. Verify the executed quantity.
3. Record the actual average entry price.
4. Record actual execution fees.
5. Associate the position with its original strategy and decision.
6. Store the approved Stop Loss and Take Profit.
7. Mark the position as `OPEN`.

For partially filled orders, create or update the position using only the executed quantity.

If additional quantity is filled later, update the existing position using the new execution details.

Do not create duplicate positions for the same execution.

## 4. Position Monitoring

Monitor every open position independently.

Track:

- Trading pair.
- Actual entry price.
- Current market price.
- Executed quantity.
- Remaining quantity.
- Stop Loss.
- Take Profit.
- Unrealized profit or loss.
- Realized profit or loss.
- Trading fees.
- Position status.

Position monitoring must use reliable current market prices.

During the Hackathon, CoinMarketCap supplies market data. After the Hackathon, Binance becomes the Market Data Provider.

The system must account for the difference between analytical market prices and actual executable Binance prices when evaluating exits.

## 5. Stop Loss Management

Stop Loss protects the position when price moves against the trade.

Rules:

- Every open position must have a valid Stop Loss plan.
- Monitor whether the Stop Loss condition has been reached.
- Trigger the configured exit procedure when the condition is met.
- Verify the actual exit order status through Binance.
- Record the actual exit price, quantity, and fees.

The exit must not be considered complete until Binance confirms the execution.

If the Stop Loss is invalid, missing, or cannot be safely maintained, raise an execution safety issue and apply the configured protection procedure.

## 6. Take Profit Management

Take Profit closes the position when the target price is reached.

Rules:

- Every position must have an approved Take Profit target.
- Monitor the target condition.
- Trigger the configured exit procedure when the target is reached.
- Verify the Binance exit order.
- Record the actual execution details.

The system must not mark a position as profitable or closed merely because a market-data candle touched the Take Profit price.

Actual execution and fees determine the final result.

## 7. Exit Execution

When an exit condition is triggered:

1. Identify the position and its remaining quantity.
2. Verify that the position is still open.
3. Check the latest available Binance balance or asset quantity.
4. Validate the applicable Binance exchange filters.
5. Calculate the valid SELL quantity.
6. Submit the Binance Spot SELL order.
7. Verify the order status.
8. Record actual executed quantity, average price, and fees.
9. Update the remaining position quantity.

All exit orders must be idempotent.

Never submit duplicate SELL orders for the same exit request.

If an exit order is partially filled, continue managing the remaining quantity according to the configured exit policy.

## 8. Position Reconciliation

The application must periodically reconcile its position records with Binance.

Compare:

- Application position quantity.
- Binance available and locked asset balances.
- Binance order history.
- Binance trade history.
- Open and pending orders.
- Actual executed quantities.

Detect:

- Missing execution records.
- Quantity discrepancies.
- Unexpected manual trades.
- Unconfirmed orders.
- Positions that are open on Binance but missing in the application.

If a discrepancy is detected:

- Record the issue.
- Prevent unsafe duplicate orders.
- Reconcile the actual exchange state.
- Update internal records only after verification.

The system must distinguish application-managed positions from unrelated assets or trades in the user's Binance account.

## 9. Position Lifecycle and Status

Recommended position statuses:

- `OPEN`
- `PARTIALLY_CLOSED`
- `CLOSING`
- `CLOSED`
- `RECONCILIATION_REQUIRED`

A position becomes `CLOSED` only when its remaining managed quantity reaches zero and the exit execution has been confirmed.

Every position must maintain its complete execution and exit history.

## 10. Profit and Loss Tracking

Calculate position performance using actual execution data.

Track:

- Entry value.
- Exit value.
- Executed quantity.
- Entry fees.
- Exit fees.
- Realized profit or loss.
- Unrealized profit or loss.

Realized P&L must account for actual fees and executed prices.

Unrealized P&L must be clearly distinguished from realized P&L.

Do not treat estimated profits as confirmed profits.

## 11. Failure Handling

Handle:

- Market data interruption.
- Binance API interruption.
- Stop Loss trigger failure.
- Take Profit trigger failure.
- Rejected exit orders.
- Partial exit fills.
- Unknown order status.
- Position quantity discrepancies.
- Application restart or workflow interruption.

Rules:

- Do not assume an exit order succeeded without Binance confirmation.
- Never blindly retry an ambiguous SELL order.
- Reconcile unknown order status before resubmission.
- Preserve position state during application or workflow recovery.
- Raise an alert when an open position cannot be monitored or protected.
- Do not silently abandon an open position after a system failure.

## 12. Execution Safety and Protection

Position Management must account for the fact that the application and Binance are separate systems.

A Stop Loss or Take Profit calculated inside the application is not automatically an exchange-side protective order.

The design must explicitly define how protection is maintained:

- Exchange-side protective orders, where supported and safely configured.
- Application-side price monitoring with automated exit execution.

The selected method must account for order compatibility, partial fills, duplicate exits, and the possibility that the application or network becomes unavailable.

Never claim that a position is protected unless the protection mechanism has been successfully established and verified.

## 13. Position Output

Maintain a structured position record containing:

- User ID.
- Position ID.
- Trading pair.
- Original decision reference.
- Entry order ID.
- Actual entry price.
- Executed quantity.
- Remaining quantity.
- Stop Loss.
- Take Profit.
- Entry fees.
- Exit orders and execution history.
- Realized P&L.
- Unrealized P&L.
- Position status.
- Open timestamp.
- Close timestamp, when applicable.

All records must be traceable to confirmed Binance executions.

## 14. Architecture Boundaries

Position Management is responsible for:

- Position creation and updates.
- Open-position monitoring.
- Stop Loss and Take Profit management.
- Exit execution coordination.
- Position reconciliation.
- Profit and Loss tracking.
- Position lifecycle management.

It is NOT responsible for:

- Collecting market data directly from providers.
- Calculating the original trading strategy.
- Approving new BUY opportunities.
- Allocating capital for new trades.
- Managing market data infrastructure.
- Replacing Binance as the execution authority.

These responsibilities belong to their respective stages.

## 15. Completion Criteria

Stage 6 is complete when:

1. Confirmed executions create accurate position records.
2. Partial fills are reflected correctly.
3. Every open position has a defined protection plan.
4. Stop Loss and Take Profit conditions are monitored.
5. Exit orders are executed and verified through Binance.
6. Duplicate exit orders are prevented.
7. Position quantities are reconciled with Binance.
8. Realized and unrealized P&L are calculated separately.
9. Position state survives application and workflow recovery.
10. Closed positions have complete execution and exit histories.

## FINAL DESIGN PRINCIPLE

Position Management must maintain control and visibility over every application-managed open position.

A position is not considered closed until Binance confirms that its remaining managed quantity has been successfully exited.



# STAGE 7: TEMPORAL ORCHESTRATION & RELIABILITY

## 1. Purpose

Temporal is responsible for orchestrating the complete trading lifecycle across all seven stages.

It coordinates market data operations, market analysis, strategy evaluation, trade decisions, execution, and position management.

It ensures that workflows are reliable, recoverable, idempotent, and safe when failures occur.

Temporal is the orchestration engine, not the trading strategy or decision-making engine.

## 2. Core Responsibilities

Temporal manages:

- Workflow orchestration.
- Market data collection scheduling.
- Candle-close event coordination.
- Multi-pair processing.
- Stage-to-stage execution.
- Retry and timeout policies.
- Failure recovery.
- Duplicate execution prevention.
- Workflow state management.
- Position monitoring coordination.
- Multi-user workflow isolation.

## 3. Main Trading Workflow

Use one central Trading Workflow to coordinate the trading process for each user and trading cycle.

The workflow coordinates:

1. Market Data Infrastructure.
2. Market Analysis.
3. Trading Strategy Engine.
4. Trade Decision Engine.
5. Trade Execution.
6. Position Management.

Each stage must execute through clearly defined workflow steps and Activities.

The central workflow must maintain the execution state and results of each stage.

## 4. Multi-Pair Processing

The system initially supports nine trading pairs:

- BTC
- ETH
- BNB
- SOL
- XRP
- HYPE
- LINK
- LTC
- TRX

The central workflow must coordinate all supported pairs within the same trading cycle.

### Processing Rules

- Each pair must be evaluated independently.
- Market analysis may run independently for different pairs.
- A failure affecting one pair must not automatically stop the other pairs.
- Qualified opportunities must be sent to centralized decision evaluation.
- Capital allocation must be coordinated before execution.
- Approved trades must follow their assigned execution priority.
- Shared account balance must never be allocated twice.

The architecture must support scaling from nine pairs to approximately 25 pairs without redesigning the workflow.

## 5. Event-Driven Market Data Coordination

The trading workflow must coordinate its execution with market data availability.

During the Hackathon:

- CoinMarketCap is the Market Data Provider.
- Binance is the Execution Provider.
- Temporal must coordinate market data updates using the capabilities of the selected CMC API.
- If CMC does not provide direct candle-close events, scheduled polling must detect newly completed candles.

After the Hackathon:

- Binance becomes both Market Data and Execution Provider.
- Binance WebSocket Kline events can trigger candle-close processing.
- REST API can be used for historical data and recovery.

### Event Handling Rules

- Process only confirmed closed candles.
- Identify each candle by trading pair, timeframe, and open timestamp.
- Prevent duplicate processing of the same candle event.
- Handle delayed and out-of-order events safely.
- Do not trigger strategy evaluation with incomplete required data.
- Ensure higher-timeframe data is sufficiently fresh before evaluating lower-timeframe confirmations.

## 6. Multi-Timeframe Coordination

The strategy depends on four timeframes:

- 4H
- 1H
- 15M
- 5M

Temporal must coordinate the availability of these timeframes without assuming that they all close simultaneously.

Rules:

- Track the latest processed candle for each timeframe.
- Ensure the required higher-timeframe conditions are available.
- Prevent stale 4H or 1H data from being treated as current.
- Associate 15M reversal confirmations with their corresponding 5M breakout confirmations.
- Prevent an old confirmation from triggering a new trade.
- Ensure each strategy evaluation uses an identifiable market-data snapshot.

The workflow must wait for required data or record an appropriate failure status when data is unavailable.

## 7. Temporal Workflow and Activity Design

Use Temporal Workflows for deterministic orchestration and Activities for external operations.

### Workflow Responsibilities

- Coordinate the trading lifecycle.
- Maintain workflow state.
- Control execution order.
- Manage timers and event coordination.
- Coordinate retries and recovery.
- Track pair-level and user-level progress.

### Activity Responsibilities

Activities perform operations that interact with external systems or produce side effects, including:

- Calling CoinMarketCap APIs.
- Calling Binance APIs.
- Reading and writing PostgreSQL.
- Accessing Redis where required.
- Running external data collection operations.
- Submitting and verifying Binance orders.
- Updating position records.

Never perform direct external API calls or database operations inside Workflow code.

Workflow logic must remain deterministic and compatible with Temporal replay.

## 8. Idempotency and Duplicate Prevention

Every important operation must be safe against repeated execution.

Implement idempotency for:

- Candle ingestion.
- Candle processing.
- Analysis execution.
- Strategy evaluation.
- Trade decision creation.
- BUY order submission.
- SELL order submission.
- Position creation and updates.

### Execution Safety

Before submitting an order:

1. Verify the execution request is unique.
2. Check whether the same decision has already been executed.
3. Reconcile any previously submitted order with Binance.
4. Submit only when it is safe to do so.

Use stable identifiers for decisions and execution requests.

For Binance orders, use a unique client order identifier and preserve it across retries.

Never assume that a timed-out API request means the order was not accepted.

## 9. Retry and Timeout Management

Define retry and timeout policies for every external operation.

### Retryable Failures

Examples:

- Temporary network failures.
- API timeouts.
- Temporary service unavailability.
- Rate-limit responses, subject to provider retry instructions.

### Non-Retryable Failures

Examples:

- Invalid API credentials.
- Invalid trading pair.
- Invalid order parameters.
- Insufficient balance.
- Exchange filter violations.

### Rules

- Use controlled exponential backoff.
- Respect external provider rate limits.
- Configure maximum retry attempts.
- Define Activity timeouts.
- Avoid uncontrolled retry loops.
- Record exhausted failures.
- Do not blindly retry order submissions.

Order-related failures require reconciliation before another submission is attempted.

## 10. Workflow Recovery

Temporal must recover interrupted workflows safely.

The system must handle:

- Backend restart.
- Worker restart.
- Network interruption.
- Activity timeout.
- Workflow interruption.
- Temporary provider outage.
- Database connectivity failure.

Rules:

- Preserve workflow execution history.
- Resume incomplete work safely.
- Do not repeat completed external operations unnecessarily.
- Reconcile uncertain Binance order states.
- Restore position monitoring.
- Prevent duplicate BUY and SELL orders.

A recovered workflow must not assume that external operations failed simply because the worker stopped.

## 11. Workflow Concurrency and Cycle Control

Prevent conflicting trading cycles for the same user.

Rules:

- Do not allow overlapping trading cycles that can make conflicting decisions.
- Coordinate shared account balance across all pairs.
- Ensure one execution request cannot be processed concurrently by multiple workers.
- Prevent multiple workflows from managing the same position without coordination.
- Allow independent users to operate concurrently.
- Use appropriate workflow IDs and database constraints to enforce uniqueness.

The concurrency model must support multiple users without mixing their trading operations.

## 12. Multi-User Isolation

Every trading workflow must be associated with a specific user.

Workflow identity and all related operations must preserve:

- User ID.
- Account connection.
- Trading configuration.
- Binance credentials reference.
- Trading cycle identifier.

Rules:

- Never use one user's Binance credentials for another user.
- Never share trading decisions across users.
- Never mix balances or positions between users.
- Isolate execution requests and position records.
- Enforce user ownership at the application and database layers.

Sensitive credentials must remain encrypted and must never be stored in Temporal workflow inputs or logs.

Use secure references to retrieve credentials inside authorized Activities.

## 13. Position Monitoring Orchestration

Temporal must coordinate the lifecycle of open positions.

Responsibilities:

- Start monitoring after confirmed execution.
- Maintain monitoring for every open position.
- Coordinate Stop Loss and Take Profit checks.
- Trigger exit operations when required.
- Handle monitoring interruptions.
- Resume monitoring after recovery.
- Stop monitoring after confirmed full closure.

Position monitoring must not depend on the original trading workflow remaining active forever.

Use an appropriate long-running position lifecycle workflow or equivalent Temporal orchestration design.

Ensure that multiple monitoring workflows cannot submit duplicate exits for the same position.

## 14. Workflow State and Persistence

Temporal must maintain workflow execution history.

The application must also persist important business state in PostgreSQL.

Persist:

- Trading cycle status.
- Pair processing status.
- Strategy evaluation references.
- Trade decision references.
- Execution references.
- Position lifecycle references.
- Failure and recovery status.

Temporal Workflow History must not replace the application's business database.

PostgreSQL remains the source of truth for application-level trading records.

Redis may be used for appropriate short-lived coordination or caching, but critical trading state must not exist only in Redis.

## 15. Logging and Monitoring

Monitor the health and progress of Temporal workflows.

Track:

- Workflow execution status.
- Activity success and failure.
- Retry counts.
- Activity duration.
- Workflow duration.
- Failed trading pairs.
- Failed trading cycles.
- Order reconciliation failures.
- Position monitoring failures.
- Worker availability.
- Queue backlog.

Use structured logs with:

- User ID.
- Workflow ID.
- Run ID.
- Trading pair.
- Activity name.
- Decision ID.
- Execution ID.
- Error details.

Never log API secrets, passwords, or sensitive credentials.

Integrate with the existing monitoring infrastructure and Sentry/observability setup.

## 16. Architecture Boundaries

Temporal Orchestration is responsible for:

- Coordinating all seven stages.
- Managing workflow execution.
- Scheduling and event coordination.
- Managing Activities.
- Handling retries and recovery.
- Preventing duplicate operations.
- Coordinating multiple pairs and users.
- Maintaining reliable position monitoring.

Temporal is NOT responsible for:

- Calculating technical indicators.
- Defining trading strategy rules.
- Making independent BUY or NO_TRADE decisions.
- Calculating capital allocation independently.
- Replacing Binance as the execution authority.
- Replacing PostgreSQL as the business data store.

Business logic belongs to the relevant application features. Temporal coordinates their execution.

## 17. Completion Criteria

Stage 7 is complete when:

1. The central trading workflow coordinates all six preceding stages.
2. All nine trading pairs can be processed within the same trading cycle.
3. The architecture supports scaling to approximately 25 pairs.
4. Multi-timeframe candle events are coordinated correctly.
5. CMC polling is supported during the Hackathon where required.
6. Future Binance WebSocket events can be integrated without redesigning the trading workflow.
7. Activities handle external API and database operations.
8. Idempotency prevents duplicate processing and orders.
9. Retries and timeouts are configured safely.
10. Interrupted workflows recover without unsafe repeated operations.
11. Overlapping cycles and conflicting executions are prevented.
12. Multiple users remain isolated.
13. Open positions continue to be monitored after recovery.
14. Workflow execution and operational failures are observable.
15. PostgreSQL retains the authoritative business records.

## FINAL DESIGN PRINCIPLE

Temporal coordinates the entire trading system reliably.

Every operation must be recoverable, every external side effect must be handled safely, and no workflow failure must result in uncontrolled duplicate trades or unmanaged positions.