import os
import sqlite3


DB_DIR = os.path.join(os.path.dirname(__file__))
DB_PATH = os.path.join(DB_DIR, "demo.sqlite")


def ensure_db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL
            )
            """
        )
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM products")
        count = cur.fetchone()[0]
        if count == 0:
            sample = [
                ("Apple iPhone 15", "phones", 999.0),
                ("Samsung Galaxy S24", "phones", 899.0),
                ("Sony WH-1000XM5", "audio", 348.0),
                ("Logitech MX Master 3S", "peripherals", 99.0),
                ("Apple MacBook Air M3", "laptops", 1299.0),
            ]
            cur.executemany(
                "INSERT INTO products(name, category, price) VALUES (?, ?, ?)", sample
            )
            conn.commit()
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    ensure_db()
    print(f"SQLite demo DB ready at: {DB_PATH}")


