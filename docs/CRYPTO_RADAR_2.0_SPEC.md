# Crypto Radar 2.0 — Product and Technical Specification

Status: approved direction, implementation not started
Baseline: stable Android 1.9.3
Working branch: feature/radar-2.0-terminal-risk

## Goals

Turn Crypto Radar into a mobile trading terminal while preserving the existing database and signal history. The first release is crypto-only. US equities on Bybit and oil remain separate future market modules with independent filters, statistics, and evaluation logic.

## Non-negotiable safety and data rules

1. Never overwrite or delete the user's existing database during app upgrade or import.
2. Keep 1.9.3 as the known-good baseline; develop on this branch and use a distinct package/version for test builds until signing and update compatibility are verified.
3. Existing signals retain their original Entry, SL, TP levels, timestamps, outcomes, and model version.
4. Imported historical signals must never be reactivated.
5. One active signal per symbol. No simultaneous active LONG and SHORT for the same symbol. An opposite signal requires the previous signal to be terminal and a confirmed reversal plus cooldown.
6. Statistics are isolated by market module, symbol, direction, strategy/model version, and signal cohort.
7. A score is a ranking/quality score, not a probability of success.
8. Missing OI/Funding data is explicitly unavailable, never silently replaced with zero.
9. UI/network/import work must not block the main thread.

## 1. Candlestick chart

### Main chart
- Real Bybit OHLCV candles, with clear distinction between closed and currently forming candles.
- Timeframes: 5m, 15m, 1h, 4h.
- Volume histogram below the price chart.
- Current-price line and readable price/time axes.
- Signal marker and immutable horizontal levels: Entry, Stop Loss, TP1, TP2, TP3.
- Signal markers open the corresponding signal details.
- Level labels remain price-anchored during pan/zoom.
- Gestures: pinch zoom, horizontal pan, crosshair/long-press candle inspection.
- Historical paging loads older candles from Bybit; do not stretch/relabel the currently loaded data.
- Cache candles locally and deduplicate by symbol + timeframe + open timestamp.

### Optional lower panels
- Volume enabled by default.
- OI, Funding, RSI, MACD are opt-in panels.
- OI/Funding panels show data coverage and last update time. If historical series is unavailable, show an honest empty state.

### Chart acceptance
- Candle OHLC values match the Bybit API for sampled timestamps.
- No gaps or duplicate candles after refresh/page-back.
- Crosshair displays timestamp, O/H/L/C and volume.
- Entry/SL/TP lines stay attached to their prices after zoom and pan.
- Chart remains responsive while network requests are in progress.

## 2. Signal card and detail screen

### Compact card
- Symbol and market type.
- LONG/SHORT and lifecycle state: ACTIVE, EXPIRED, CANCELLED, CLOSED, HISTORICAL.
- Quality score with explicit “score, not probability” explanation.
- Entry, current price, SL, TP1–TP3.
- Unrealized/realized movement in percent and R.
- Entry timeframe and confirmation/context timeframes.
- Signal age and last update.
- Late-entry state: VALID, CAUTION, MISSED.

### Expanded detail
- Embedded candlestick chart with signal levels.
- Reason codes: relative/absolute turnover, OI change, funding, price impulse, spread/liquidity, 1h confirmation, 4h context.
- Confirmed and missing conditions shown separately.
- Risk/reward and position-size calculator (informational only; no order placement).
- Full immutable event timeline: created, updated, target touched, stop touched, expired/cancelled/closed.
- Preserve original levels and every subsequent adjustment as separate versioned events. Never rewrite historical parameters.

## 3. Wider SL/TP model — required change

The next model must widen Stop Loss and all Take Profit distances to at least 2x the current model's corresponding distances, measured from the same entry price. “2x” means distance, not multiplying the price.

Let:
- dSL_old = absolute distance from entry to the current model's SL.
- dTPn_old = absolute distance from entry to the current model's TPn.
- dSL_new and dTPn_new = new distances.

Hard minimum:
- dSL_new >= 2 * dSL_old
- dTP1_new >= 2 * dTP1_old
- dTP2_new >= 2 * dTP2_old
- dTP3_new >= 2 * dTP3_old

Directional price placement must be correct for LONG and SHORT. Use absolute price distances and direction-aware arithmetic.

### Volatility-aware placement
- Use ATR/realized volatility and nearby market structure to avoid arbitrary fixed percentages.
- The 2x baseline is a floor, not a reason to ignore volatility or structure.
- Calculate risk/reward after widening. If the resulting geometry is poor or the structural stop is impractically wide, mark the setup unsuitable or lower its ranking; do not silently shrink levels below the 2x floor.
- Do not move SL to breakeven or trail it in this first implementation unless that is explicitly recorded as a separate strategy rule.
- Keep legacy and wide-model cohorts separate. Never mix their performance as if they were generated by the same model.

### Evaluation and statistics
Track per signal:
- initial and final SL/TP distances;
- model version and parameter snapshot;
- whether SL/TP1/TP2/TP3 were touched, and in what order;
- Maximum Favorable Excursion (MFE) and Maximum Adverse Excursion (MAE);
- realized and unrealized return in percent and R;
- time to each event;
- fees/slippage assumptions if net performance is estimated.

Compare legacy and wide model on identical historical windows and symbol/timeframe cohorts where possible. Show sample size and uncertainty. Do not claim wider levels improve performance until data supports it.

### SL/TP acceptance
- Unit tests cover LONG and SHORT price direction.
- Every new distance is at least twice the corresponding legacy distance.
- TP ordering is monotonic in the direction of the trade.
- SL is on the loss side of Entry.
- No changes to historical signal levels or outcomes.
- Backtest/event replay includes intrabar ambiguity handling: if SL and TP are both inside one candle and sequence cannot be known, mark ambiguous or use conservative ordering; do not assume the favorable outcome.

## 4. Market activity radar

Separate events from actionable signals. Detect:
- unusual turnover (absolute threshold + rolling 7-day median/baseline);
- OI surge or contraction;
- price acceleration;
- price/volume confirmation;
- price/OI divergence;
- extreme funding;
- spread/liquidity anomaly.

A market event alone does not create a LONG/SHORT signal. Volume must not dominate the composite score. Apply a low-liquidity/tiny-base guard.

## 5. Main navigation

Proposed five destinations:
1. Radar — active signals, watchlist, scanner health.
2. Market — symbol search and full chart.
3. Activity — market anomalies/events.
4. Journal — signal history and event timeline.
5. Analytics — performance by symbol, direction, strategy version, conditions, and time window.

Settings, database backup/export/import, and notification controls stay outside the primary navigation.

## 6. Analytics and journal

- Isolate statistics by market, symbol, direction, model version, and strategy cohort.
- Show sample size next to all rates and averages.
- Distinguish hit rate from expectancy and R-multiple performance.
- Show TP1/TP2/TP3 reach rates separately.
- Show MFE/MAE distributions and time-to-target.
- Journal must preserve the immutable event sequence and original signal snapshot.
- Historical imported rows remain historical and are excluded from live active-signal counts.

## 7. Risk calculator

Informational calculator only:
- account equity input;
- risk budget per trade;
- entry and SL distance;
- estimated position size;
- risk/reward and target returns.
No exchange order execution in this phase.

## 8. Implementation order

Phase 0 — inspect current 1.9.3 source, schema, chart implementation, scanner and signal evaluation; establish database backup/restore test.
Phase 1 — add schema/model versioning and tests for signal lifecycle, symbol isolation, and legacy/wide cohorts.
Phase 2 — implement wider volatility-aware SL/TP model and deterministic replay/backtest.
Phase 3 — implement chart engine and history paging.
Phase 4 — implement signal card/detail and immutable timeline.
Phase 5 — implement market activity, journal, analytics and risk calculator.
Phase 6 — Android device QA, migration QA, performance and export/import regression.

## 9. Release gates

- No regression in 1.9.3 data import/export.
- Upgrade/migration tested on a copy of the user's database before any production install.
- Existing history counts and IDs preserved.
- No cross-symbol or cross-direction statistics contamination.
- Contradictory active signals blocked.
- Chart values verified against Bybit.
- SL/TP 2x floor verified by automated tests.
- APK package/signing compatibility explicitly verified before distributing an update.
