# Crypto Radar Signal Contract v1

Status: app-side signal identity, SQLite outbox, and shared-Downloads export are committed on `feature/radar-2.0-terminal-risk`; Telegram consumer is not enabled. The installed 2.0.4 app is unchanged.

## Goal

The Android app is the single source of truth for signal generation. The Termux Telegram process becomes a delivery adapter and must not independently rescore or recreate signals. Both surfaces refer to the same immutable signal event.

## Canonical identity

- `signal_key`: stable string, generated once by the producer as `CR1-{SHA256}`.
- Hash input (UTF-8, exact order, pipe-delimited): `market|category|symbol|timeframe|direction|candle_start_ms|strategy_version`.
- Initial values: `market=CRYPTO`, `category=linear`, `timeframe=15m`, `strategy_version=radar-2.0`.
- The Android SQLite integer `signals.id` remains the local primary key. It is not exposed as the cross-component ID.
- Re-scans update observations for an existing episode; they do not mint a new identity for the same key.

## Event schema

Required fields:
- `schema_version`: integer, initially 1
- `signal_key`: canonical identity above
- `market`, `category`, `symbol`, `timeframe`
- `direction`: LONG, SHORT, or WATCH
- `strategy_version`, `risk_model`
- `created_at_ms`, `candle_start_ms`
- `entry_price`, `score`
- `status`: ACTIVE, WATCH, EXPIRED, INVALIDATED, RESOLVED
- `source`: android_app
- `metrics`: volume_ratio, price_change_15m_pct, price_change_1h_pct, price_change_4h_pct, oi_change_pct, funding_pct, spread_pct, market_cap_usd
- `levels`: stop_loss, take_profit_1, take_profit_2, take_profit_3
- `invalidation_reason`, `reasons`

Nullable market data stays null when unavailable. Never coerce missing OI, funding, spread, or market cap to zero.

## Risk and scoring

- Score is a ranking score out of 100, never a probability.
- Signal eligibility, direction confirmation, reversal guard, cooldown, and SL/TP are calculated once by the Android scanner.
- Telegram must display the producer's values verbatim and must not independently calculate a different score, direction, or levels.
- Keep LEGACY and WIDE_2X risk cohorts distinct. Do not mix their outcome statistics.
- Do not alter existing historical rows or recalculate old signals.

## Delivery and deduplication

- First implementation target: Android writes an append-only JSONL outbox event after the database transaction commits.
- Termux bot reads the outbox, sends Telegram notification, then records `signal_key` as delivered.
- Delivery is at-least-once with consumer-side deduplication. A failed Telegram send must not mark the event delivered.
- The outbox event is immutable. Lifecycle changes are separate events referencing the same `signal_key`.
- No bot-side independent market scan once app-to-bot delivery is enabled. Keep the current scanner available behind a disabled feature flag until parity and delivery tests pass.

## Database migration plan

- Increment SQLite schema from 7 only after backup/restore and migration tests.
- Add nullable `signal_key`, `strategy_version`, `timeframe`, and `source` columns to `signals`.
- Add a unique index on non-null `signal_key`.
- Existing integer IDs and historical data remain unchanged; old rows retain null `signal_key` and are labelled legacy in exports.
- Add an outbox table with unique `event_id`, `signal_key`, event type, payload JSON, creation timestamp, and delivery state.
- Migration must be additive and transactional; test on a copy of a real 2.0.4 database before any APK is offered.

## Acceptance tests

1. Same candle and strategy produce identical `signal_key` on repeated scans.
2. App and Telegram display identical direction, score, entry, SL and TP.
3. One signal produces at most one Telegram alert, including after Termux restart.
4. Telegram send failure retries without losing the event.
5. Opposite active signal remains blocked by the app's existing guard.
6. Existing signal IDs, observations, outcomes, candles, and user history survive migration/export/import.
7. WATCH never appears as a trade entry alert.
8. No API credentials or Telegram bot token are written into the APK or event payload.
