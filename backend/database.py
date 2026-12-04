
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "..", "database")
DB_PATH = os.path.join(DB_DIR, "supply.db")

def get_connection():
    os.makedirs(DB_DIR, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            stock REAL NOT NULL,
            consumption REAL NOT NULL,
            minimum REAL NOT NULL,
            unit TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            level TEXT NOT NULL,
            message TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource TEXT NOT NULL,
            stock REAL NOT NULL,
            recorded_at TEXT NOT NULL
        )
    """)

    sample_data = [
        ("Food", 800, 50, 200, "kg"),
        ("Medicine", 120, 10, 50, "units"),
        ("Fuel", 500, 35, 150, "litres"),
        ("Water", 900, 100, 300, "litres")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO inventory
        (name, stock, consumption, minimum, unit)
        VALUES (?, ?, ?, ?, ?)
    """, sample_data)

    connection.commit()
    connection.close()

def get_inventory():
    connection = get_connection()
    rows = connection.execute(
        "SELECT * FROM inventory ORDER BY id"
    ).fetchall()
    connection.close()
    return [dict(row) for row in rows]

def update_inventory(name, stock, consumption, minimum):
    connection = get_connection()

    cursor = connection.execute("""
        UPDATE inventory
        SET stock=?, consumption=?, minimum=?
        WHERE name=?
    """, (stock, consumption, minimum, name))

    connection.commit()
    connection.close()

    return cursor.rowcount > 0

def get_alerts():
    connection = get_connection()
    rows = connection.execute(
        "SELECT * FROM alerts ORDER BY id DESC"
    ).fetchall()
    connection.close()
    return [dict(row) for row in rows]

def save_alert(level, message, date):
    connection = get_connection()

    connection.execute("""
        INSERT INTO alerts (level, message, date)
        VALUES (?, ?, ?)
    """, (level, message, date))

    connection.commit()
    connection.close()

def save_stock_history(resource, stock, recorded_at):
    connection = get_connection()

    connection.execute("""
        INSERT INTO stock_history (resource, stock, recorded_at)
        VALUES (?, ?, ?)
    """, (resource, stock, recorded_at))

    connection.commit()
    connection.close()
