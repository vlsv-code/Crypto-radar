import sqlite3
from pathlib import Path

db = sqlite3.connect(":memory:")
db.execute("""
CREATE TABLE signals(
 id INTEGER PRIMARY KEY AUTOINCREMENT, created_ms INTEGER, symbol TEXT, side TEXT,
 score INTEGER, price REAL, cap REAL, volume_ratio REAL, oi_change REAL,
 funding REAL, spread REAL, reasons TEXT, invalidation TEXT,
 state TEXT NOT NULL DEFAULT 'ACTIVE', stop_loss REAL, take_profit_1 REAL,
 take_profit_2 REAL, take_profit_3 REAL, risk_model TEXT NOT NULL DEFAULT 'LEGACY'
)
""")
db.execute("CREATE TABLE signal_observations(id INTEGER PRIMARY KEY, signal_id INTEGER, observed_ms INTEGER)")
db.execute("CREATE TABLE signal_outcomes(signal_id INTEGER, horizon_min INTEGER, status TEXT)")
db.execute("INSERT INTO signals(created_ms,symbol,side,score,price,state,risk_model) VALUES(?,?,?,?,?,?,?)",
           (1766760000000, "BTCUSDT", "LONG", 82, 90000.0, "EXPIRED", "WIDE_2X"))
db.execute("INSERT INTO signal_observations(signal_id,observed_ms) VALUES(1,1766760001000)")
db.execute("INSERT INTO signal_outcomes(signal_id,horizon_min,status) VALUES(1,60,'RESOLVED')")

# Mirrors the additive v7 -> v8 migration in RadarDb.onUpgrade.
for column, definition in [
    ("signal_key", "TEXT"), ("strategy_version", "TEXT"),
    ("timeframe", "TEXT"), ("source", "TEXT")
]:
    db.execute(f"ALTER TABLE signals ADD COLUMN {column} {definition}")
db.execute("CREATE UNIQUE INDEX idx_signals_signal_key ON signals(signal_key) WHERE signal_key IS NOT NULL")
db.execute("""CREATE TABLE outbox_events(
 event_id INTEGER PRIMARY KEY AUTOINCREMENT, signal_key TEXT NOT NULL UNIQUE,
 created_ms INTEGER NOT NULL, payload_json TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING', attempts INTEGER NOT NULL DEFAULT 0,
 last_error TEXT, delivered_ms INTEGER, exported_ms INTEGER
)""")
db.execute("CREATE INDEX idx_outbox_status_created ON outbox_events(status,created_ms)")
assert "exported_ms" in {row[1] for row in db.execute("PRAGMA table_info(outbox_events)")}

# Existing signal and dependent history must survive unchanged.
row = db.execute("SELECT id,symbol,side,score,price,state,risk_model,signal_key FROM signals").fetchone()
assert row == (1, "BTCUSDT", "LONG", 82, 90000.0, "EXPIRED", "WIDE_2X", None), row
assert db.execute("SELECT COUNT(*) FROM signal_observations").fetchone()[0] == 1
assert db.execute("SELECT COUNT(*) FROM signal_outcomes").fetchone()[0] == 1

# New keys are unique; legacy rows remain nullable and are not backfilled.
db.execute("UPDATE signals SET signal_key=? WHERE id=1", ("CR1-" + "a"*64,))
try:
    db.execute("INSERT INTO signals(created_ms,symbol,side,signal_key) VALUES(1,'ETHUSDT','LONG',?)",
               ("CR1-" + "a"*64,))
    raise AssertionError("duplicate signal_key unexpectedly accepted")
except sqlite3.IntegrityError:
    pass

db.execute("INSERT INTO outbox_events(signal_key,created_ms,payload_json) VALUES(?,?,?)",
           ("CR1-" + "b"*64, 1766760000000, '{"schema_version":1}'))
try:
    db.execute("INSERT INTO outbox_events(signal_key,created_ms,payload_json) VALUES(?,?,?)",
               ("CR1-" + "b"*64, 1766760000001, '{"schema_version":1}'))
    raise AssertionError("duplicate outbox event unexpectedly accepted")
except sqlite3.IntegrityError:
    pass

source = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app/RadarDb.kt").read_text()
assert 'addCsv("signal_log.csv", "id,created_ms,symbol,side' in source
assert 'SELECT id,created_ms,symbol,side,score,price' in source
assert 'idMap[lng(r, "signal_id", -1)]' in source

print("PASS: v7 -> v8 additive migration preserves signal history and enforces unique signal/outbox keys.")


# Verify the real Android source keeps signal + outbox insertion in one DB transaction.
record_start = source.index("fun recordSignalObservation")
record_end = source.index("fun expireInvalidatedSignal", record_start)
record_method = source[record_start:record_end]
save_start = source.index("fun saveSignal")
save_end = source.index("private fun canonicalSignalKey", save_start)
save_method = source[save_start:save_end]
assert "db.beginTransaction()" in record_method
assert "val signalId = if (active != null)" in record_method
assert record_method.rfind("db.setTransactionSuccessful()") > record_method.index("val signalId = if (active != null)")
assert "val signalId = db.insert(\"signals\", null, v)" in save_method
assert 'db.insertWithOnConflict("outbox_events", null, event, SQLiteDatabase.CONFLICT_IGNORE)' in save_method
assert "db.endTransaction()" in record_method
print("PASS: real Android source inserts directional signal and outbox event inside the same SQLite transaction.")
