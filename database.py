"""
database.py
-----------
SQLite database setup and helper functions for Equity Trade Pro.

Usage:
    python database.py      # Creates / resets equity_pro.db with seed data
    import database as db   # Use in app.py
"""

import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

DB_PATH = "equity_pro.db"


# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create all tables if they don't exist (safe to call on every startup)."""
    conn = get_db()
    _create_tables(conn)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Table creation
# ---------------------------------------------------------------------------

def _create_tables(conn):
    conn.executescript("""
    -- Users
    CREATE TABLE IF NOT EXISTS users (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        name              TEXT    NOT NULL,
        email             TEXT    NOT NULL UNIQUE,
        phone             TEXT    DEFAULT '',
        password_hash     TEXT    NOT NULL,
        is_admin          INTEGER DEFAULT 0,
        balance           REAL    DEFAULT 100000,
        available_balance REAL    DEFAULT 100000,
        created_at        TEXT    DEFAULT (datetime('now'))
    );

    -- Stocks
    CREATE TABLE IF NOT EXISTS stocks (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol      TEXT    NOT NULL UNIQUE,
        name        TEXT    NOT NULL,
        exchange    TEXT    NOT NULL DEFAULT 'NSE',
        sector      TEXT    DEFAULT 'General',
        currency    TEXT    DEFAULT 'INR',
        ltp         REAL    DEFAULT 0,
        open        REAL    DEFAULT 0,
        high        REAL    DEFAULT 0,
        low         REAL    DEFAULT 0,
        close       REAL    DEFAULT 0,
        prev_close  REAL    DEFAULT 0,
        volume      INTEGER DEFAULT 0,
        change_pct  REAL    DEFAULT 0,
        pe          REAL    DEFAULT 0,
        market_cap  REAL    DEFAULT 0,
        div_yield   REAL    DEFAULT 0,
        rsi         REAL    DEFAULT 50,
        sma20       REAL    DEFAULT 0,
        ema50       REAL    DEFAULT 0,
        high52      REAL    DEFAULT 0,
        low52       REAL    DEFAULT 0,
        updated_at  TEXT    DEFAULT (datetime('now'))
    );

    -- Holdings
    CREATE TABLE IF NOT EXISTS holdings (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL REFERENCES users(id),
        symbol      TEXT    NOT NULL,
        quantity    INTEGER DEFAULT 0,
        avg_price   REAL    DEFAULT 0,
        created_at  TEXT    DEFAULT (datetime('now')),
        UNIQUE(user_id, symbol)
    );

    -- Folders (watchlist grouping)
    CREATE TABLE IF NOT EXISTS folders (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL REFERENCES users(id),
        name       TEXT    NOT NULL,
        created_at TEXT    DEFAULT (datetime('now'))
    );

    -- Watchlist
    CREATE TABLE IF NOT EXISTS watchlist (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL REFERENCES users(id),
        folder_id  INTEGER REFERENCES folders(id),
        symbol     TEXT    NOT NULL,
        created_at TEXT    DEFAULT (datetime('now')),
        UNIQUE(user_id, folder_id, symbol)
    );

    -- Orders
    CREATE TABLE IF NOT EXISTS orders (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id   TEXT    NOT NULL UNIQUE,
        user_id    INTEGER NOT NULL REFERENCES users(id),
        symbol     TEXT    NOT NULL,
        order_type TEXT    NOT NULL,   -- BUY / SELL
        order_mode TEXT    DEFAULT 'Market',
        quantity   INTEGER NOT NULL,
        price      REAL    NOT NULL,
        duration   TEXT    DEFAULT 'DAY',
        status     TEXT    DEFAULT 'NEW',
        created_at TEXT    DEFAULT (datetime('now'))
    );

    -- Transactions (completed fills)
    CREATE TABLE IF NOT EXISTS transactions (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id       INTEGER NOT NULL REFERENCES users(id),
        type          TEXT    NOT NULL,   -- BUY / SELL
        symbol        TEXT    NOT NULL,
        quantity      INTEGER NOT NULL,
        price         REAL    NOT NULL,
        amount        REAL    NOT NULL,
        commission    REAL    DEFAULT 0,
        exchange_fee  REAL    DEFAULT 0,
        gst           REAL    DEFAULT 0,
        total_charges REAL    DEFAULT 0,
        created_at    TEXT    DEFAULT (datetime('now'))
    );

    -- Price Alerts
    CREATE TABLE IF NOT EXISTS alerts (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id      INTEGER NOT NULL REFERENCES users(id),
        symbol       TEXT    NOT NULL,
        target_price REAL    NOT NULL,
        status       TEXT    DEFAULT 'ACTIVE',   -- ACTIVE / TRIGGERED
        triggered_at TEXT,
        created_at   TEXT    DEFAULT (datetime('now'))
    );

    -- In-app Notifications
    CREATE TABLE IF NOT EXISTS notifications (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL REFERENCES users(id),
        title      TEXT    NOT NULL,
        message    TEXT    NOT NULL,
        type       TEXT    DEFAULT 'info',   -- info / success / alert / warning
        icon       TEXT    DEFAULT '🔔',
        is_read    INTEGER DEFAULT 0,
        created_at TEXT    DEFAULT (datetime('now'))
    );

    -- Activity / Audit Logs
    CREATE TABLE IF NOT EXISTS activity_logs (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER REFERENCES users(id),
        action     TEXT    NOT NULL,
        details    TEXT    DEFAULT '',
        ip         TEXT    DEFAULT '',
        created_at TEXT    DEFAULT (datetime('now'))
    );
    """)


# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SEED_STOCKS = [
    # symbol, name, exchange, sector, currency, ltp, open, high, low, close, prev_close, volume, change_pct, pe, market_cap, div_yield, rsi, sma20, ema50, high52, low52
    ("TCS",        "Tata Consultancy Services",  "NSE",    "IT",         "INR", 3842.50, 3820.00, 3875.00, 3810.00, 3840.00, 3815.00,  2845620, 0.72,  32.5, 1405000, 1.25, 55.2, 3830.0, 3810.0, 4120.0, 3180.0),
    ("INFY",       "Infosys Limited",             "NSE",    "IT",         "INR", 1585.30, 1575.00, 1598.00, 1570.00, 1580.00, 1572.00,  3521480, 0.46,  28.8,  660000, 1.45, 48.7, 1578.0, 1560.0, 1720.0, 1340.0),
    ("WIPRO",      "Wipro Limited",               "NSE",    "IT",         "INR",  452.80,  448.00,  458.00,  445.00,  450.00,  448.00,  5892340, 0.85,  24.2,  237000, 0.35, 62.3,  450.0,  445.0,  510.0,  380.0),
    ("HCLTECH",    "HCL Technologies",            "NSE",    "IT",         "INR", 1412.65, 1400.00, 1425.00, 1395.00, 1408.00, 1400.00,  1823450, 0.33,  26.1,  382000, 1.10, 51.8, 1405.0, 1395.0, 1560.0, 1180.0),
    ("RELIANCE",   "Reliance Industries",         "NSE",    "Energy",     "INR", 2523.45, 2500.00, 2548.00, 2495.00, 2510.00, 2500.00,  4523680, 0.54,  28.2, 1720000, 0.30, 58.1, 2510.0, 2490.0, 2680.0, 2120.0),
    ("HDFCBANK",   "HDFC Bank Limited",           "NSE",    "Banking",    "INR", 1654.30, 1645.00, 1668.00, 1640.00, 1650.00, 1642.00,  3214560, 0.26,  19.8, 1250000, 1.10, 45.3, 1648.0, 1640.0, 1780.0, 1420.0),
    ("ICICIBANK",  "ICICI Bank Limited",          "NSE",    "Banking",    "INR", 1052.80, 1045.00, 1062.00, 1040.00, 1048.00, 1045.00,  5623480, 0.37,  18.5,  735000, 0.95, 52.6, 1048.0, 1040.0, 1120.0,  880.0),
    ("SBI",        "State Bank of India",         "NSE",    "Banking",    "INR",  624.50,  620.00,  632.00,  618.00,  622.00,  620.00,  8923450, 0.40,  10.2,  558000, 1.80, 47.8,  622.0,  618.0,  680.0,  520.0),
    ("TATAMOTORS", "Tata Motors Limited",         "NSE",    "Auto",       "INR",  652.40,  645.00,  660.00,  642.00,  648.00,  645.00,  9823450, 0.68,   8.2,  238000, 0.45, 65.4,  650.0,  642.0,  720.0,  480.0),
    ("ITC",        "ITC Limited",                 "NSE",    "FMCG",       "INR",  442.85,  440.00,  448.00,  438.00,  441.00,  440.00, 15234560, 0.42,  26.8,  550000, 2.80, 54.2,  441.0,  438.0,  480.0,  380.0),
    ("SUNPHARMA",  "Sun Pharma Industries",       "NSE",    "Pharma",     "INR", 1205.80, 1195.00, 1218.00, 1190.00, 1200.00, 1195.00,  2823450, 0.48,  35.2,  290000, 0.85, 47.3, 1200.0, 1190.0, 1320.0,  980.0),
    ("TATASTEEL",  "Tata Steel Limited",          "NSE",    "Metal",      "INR",  142.35,  140.00,  145.00,  139.00,  141.00,  140.00, 25234560, 1.68,   8.5,  176000, 1.20, 68.5,  141.0,  139.0,  158.0,  105.0),
    ("BAJFINANCE", "Bajaj Finance Limited",       "NSE",    "Finance",    "INR", 6842.50, 6800.00, 6900.00, 6780.00, 6820.00, 6810.00,  1234560, 0.47,  32.8,  412000, 0.40, 49.6, 6830.0, 6810.0, 7200.0, 5600.0),
    ("AXISBANK",   "Axis Bank Limited",           "NSE",    "Banking",    "INR", 1045.60, 1038.00, 1055.00, 1032.00, 1042.00, 1040.00,  4523680, 0.54,  15.2,  321000, 0.95, 53.2, 1042.0, 1035.0, 1120.0,  890.0),
    ("LT",         "Larsen & Toubro",             "NSE",    "Infra",      "INR", 3285.40, 3260.00, 3310.00, 3250.00, 3275.00, 3265.00,  1823450, 0.62,  30.5,  462000, 1.00, 56.8, 3270.0, 3250.0, 3520.0, 2780.0),
    ("MARUTI",     "Maruti Suzuki India",         "NSE",    "Auto",       "INR", 10542.30,10480.00,10620.00,10450.00,10510.00,10495.00,  823450, 0.45,  25.8,  318000, 1.20, 50.4,10510.0,10490.0,11200.0, 9100.0),
    ("AAPL",       "Apple Inc.",                  "NASDAQ", "Technology", "USD",  192.53,  191.00,  194.50,  190.20,  191.80,  191.20, 54236000, 0.37,  31.2, 2980000, 0.55, 58.3,  191.5,  190.5,  210.0,  152.0),
    ("GOOGL",      "Alphabet Inc.",               "NASDAQ", "Technology", "USD",  176.42,  175.00,  178.50,  174.10,  175.80,  175.20, 28456000, 0.35,  26.8, 2180000, 0.00, 52.1,  175.5,  174.5,  185.0,  138.0),
    ("MSFT",       "Microsoft Corporation",       "NASDAQ", "Technology", "USD",  421.35,  418.00,  425.00,  416.80,  419.50,  418.80, 22145000, 0.44,  37.5, 3128000, 0.72, 46.8,  419.0,  417.5,  445.0,  350.0),
    ("TSLA",       "Tesla Inc.",                  "NASDAQ", "Auto",       "USD",  248.42,  245.00,  252.00,  243.50,  246.80,  245.20, 95236000, 1.04,  78.5,  790000, 0.00, 68.2,  246.5,  244.0,  280.0,  180.0),
    ("NVDA",       "NVIDIA Corporation",          "NASDAQ", "Technology", "USD",  882.56,  875.00,  892.00,  870.50,  878.20,  875.80, 42236000, 0.48,  72.8, 2170000, 0.02, 64.5,  878.0,  873.5,  920.0,  450.0),
    ("AMZN",       "Amazon.com Inc.",             "NASDAQ", "Technology", "USD",  185.25,  183.00,  187.50,  182.30,  184.50,  183.80, 35124000, 0.79,  45.2, 1940000, 0.00, 61.3,  184.0,  182.5,  198.0,  148.0),
    ("META",       "Meta Platforms Inc.",         "NASDAQ", "Technology", "USD",  521.84,  518.00,  526.50,  515.80,  520.40,  519.20, 18923000, 0.51,  28.4, 1320000, 0.00, 55.7,  520.0,  517.5,  545.0,  420.0),
]


def seed_db():
    """
    Insert seed data into a freshly created database.
    Skips if users already exist (idempotent).
    """
    conn = get_db()

    # Skip if already seeded
    existing = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing > 0:
        conn.close()
        print("[DB] Already seeded — skipping.")
        return

    print("[DB] Seeding database…")

    # --- Admin user ---
    admin_hash = generate_password_hash("admin123")
    conn.execute(
        "INSERT INTO users (name, email, phone, password_hash, is_admin, balance, available_balance) VALUES (?,?,?,?,?,?,?)",
        ("Admin User", "admin@equitypro.com", "9000000000", admin_hash, 1, 10000000, 10000000)
    )
    admin_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute("INSERT INTO folders (user_id, name) VALUES (?, 'Default')", (admin_id,))

    # --- Demo user ---
    user_hash = generate_password_hash("password123")
    conn.execute(
        "INSERT INTO users (name, email, phone, password_hash, is_admin, balance, available_balance) VALUES (?,?,?,?,?,?,?)",
        ("Leena Sharma", "leena@gmail.com", "9876543210", user_hash, 0, 250000, 180450)
    )
    user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute("INSERT INTO folders (user_id, name) VALUES (?, 'Default')", (user_id,))
    conn.execute("INSERT INTO folders (user_id, name) VALUES (?, 'Tech Stocks')", (user_id,))
    folder_id = conn.execute("SELECT id FROM folders WHERE user_id=? AND name='Default'", (user_id,)).fetchone()[0]
    folder2_id = conn.execute("SELECT id FROM folders WHERE user_id=? AND name='Tech Stocks'", (user_id,)).fetchone()[0]

    # --- Stocks ---
    for s in SEED_STOCKS:
        conn.execute("""
            INSERT OR IGNORE INTO stocks
            (symbol, name, exchange, sector, currency, ltp, open, high, low, close, prev_close,
             volume, change_pct, pe, market_cap, div_yield, rsi, sma20, ema50, high52, low52)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, s)

    # --- Demo holdings (Leena already owns some shares) ---
    demo_holdings = [
        (user_id, "INFY",      10,  1520.50),
        (user_id, "TCS",        5,  3650.00),
        (user_id, "RELIANCE",   3,  2480.00),
        (user_id, "AAPL",       8,   178.40),
        (user_id, "NVDA",       2,   680.00),
    ]
    for uid, sym, qty, avg in demo_holdings:
        conn.execute(
            "INSERT OR IGNORE INTO holdings (user_id, symbol, quantity, avg_price) VALUES (?,?,?,?)",
            (uid, sym, qty, avg)
        )

    # --- Demo orders ---
    demo_orders = [
        ("ORD-0001", user_id, "INFY",      "BUY",  "Market", 10, 1520.50, "DAY", "EXECUTED"),
        ("ORD-0002", user_id, "TCS",       "BUY",  "Limit",   5, 3680.00, "DAY", "EXECUTED"),
        ("ORD-0003", user_id, "RELIANCE",  "BUY",  "Market",  3, 2480.00, "DAY", "EXECUTED"),
        ("ORD-0004", user_id, "AAPL",      "BUY",  "Market",  8,  178.40, "DAY", "EXECUTED"),
        ("ORD-0005", user_id, "NVDA",      "BUY",  "Limit",   2,  680.00, "DAY", "EXECUTED"),
        ("ORD-0006", user_id, "WIPRO",     "BUY",  "Limit",   5,  460.00, "DAY", "NEW"),
        ("ORD-0007", user_id, "HDFCBANK",  "SELL", "Market",  2, 1645.00, "DAY", "CANCELLED"),
    ]
    for o in demo_orders:
        conn.execute("""
            INSERT OR IGNORE INTO orders
            (order_id, user_id, symbol, order_type, order_mode, quantity, price, duration, status)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, o)

    # --- Demo transactions (the fills that created the holdings) ---
    demo_tx = [
        (user_id, "BUY",  "INFY",     10, 1520.50, 15205.00),
        (user_id, "BUY",  "TCS",       5, 3650.00, 18250.00),
        (user_id, "BUY",  "RELIANCE",  3, 2480.00,  7440.00),
        (user_id, "BUY",  "AAPL",      8,  178.40,  1427.20),
        (user_id, "BUY",  "NVDA",      2,  680.00,  1360.00),
    ]
    for t in demo_tx:
        uid, ttype, sym, qty, price, amt = t
        charges = calc_charges(amt)
        conn.execute("""
            INSERT INTO transactions
            (user_id, type, symbol, quantity, price, amount, commission, exchange_fee, gst, total_charges)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (uid, ttype, sym, qty, price, amt,
              charges["commission"], charges["exchange_fee"],
              charges["gst"], charges["total_charges"]))

    # --- Demo watchlist ---
    wl_items = [
        (user_id, folder_id,  "TCS"),
        (user_id, folder_id,  "INFY"),
        (user_id, folder_id,  "WIPRO"),
        (user_id, folder2_id, "AAPL"),
        (user_id, folder2_id, "MSFT"),
        (user_id, folder2_id, "NVDA"),
    ]
    for uid, fid, sym in wl_items:
        conn.execute(
            "INSERT OR IGNORE INTO watchlist (user_id, folder_id, symbol) VALUES (?,?,?)",
            (uid, fid, sym)
        )

    # --- Demo alerts ---
    conn.execute(
        "INSERT INTO alerts (user_id, symbol, target_price) VALUES (?,?,?)",
        (user_id, "INFY", 1650.00)
    )
    conn.execute(
        "INSERT INTO alerts (user_id, symbol, target_price) VALUES (?,?,?)",
        (user_id, "TCS", 4000.00)
    )

    # --- Welcome notification ---
    create_notification(conn, user_id,
                        "Welcome to Equity Trade Pro! 🎉",
                        "Your account is set up with ₹2,50,000 balance. Start trading!",
                        "success", "🎉")
    create_notification(conn, user_id,
                        "Demo Holdings Added",
                        "You have INFY (×10), TCS (×5), RELIANCE (×3), AAPL (×8), NVDA (×2) in your portfolio.",
                        "info", "💼")

    conn.commit()
    conn.close()
    print("[DB] Seed complete.")


# ---------------------------------------------------------------------------
# Helper functions used by app.py
# ---------------------------------------------------------------------------

def next_order_id(conn):
    """Generate the next sequential order ID (ORD-XXXX)."""
    row = conn.execute("SELECT COUNT(*) FROM orders").fetchone()
    return f"ORD-{row[0] + 1:04d}"


def calc_charges(amount: float) -> dict:
    """
    Simplified Indian brokerage charge model:
      • Commission   : 0.1 % of trade value  (min ₹20)
      • Exchange fee : 0.005 % of trade value
      • GST          : 18 % on (commission + exchange_fee)
    """
    commission   = max(20.0, amount * 0.001)
    exchange_fee = amount * 0.00005
    gst          = (commission + exchange_fee) * 0.18
    total        = commission + exchange_fee + gst
    return {
        "commission":    round(commission, 2),
        "exchange_fee":  round(exchange_fee, 2),
        "gst":           round(gst, 2),
        "total_charges": round(total, 2),
    }


def create_notification(conn, user_id: int, title: str, message: str,
                         ntype: str = "info", icon: str = "🔔"):
    conn.execute(
        "INSERT INTO notifications (user_id, title, message, type, icon) VALUES (?,?,?,?,?)",
        (user_id, title, message, ntype, icon)
    )


def log_activity(conn, user_id, action: str, details: str = "", ip: str = ""):
    conn.execute(
        "INSERT INTO activity_logs (user_id, action, details, ip) VALUES (?,?,?,?)",
        (user_id, action, details, ip)
    )


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if os.path.exists(DB_PATH):
        resp = input(f"'{DB_PATH}' already exists. Delete and recreate? [y/N]: ").strip().lower()
        if resp == "y":
            os.remove(DB_PATH)
            print(f"[DB] Deleted existing '{DB_PATH}'.")
        else:
            print("[DB] Aborted.")
            exit(0)

    conn = get_db()
    _create_tables(conn)
    conn.commit()
    conn.close()
    seed_db()
    print(f"[DB] '{DB_PATH}' ready.")
    print()
    print("Demo accounts:")
    print("  👤  leena@gmail.com   / password123")
    print("  🔐  admin@equitypro.com / admin123")