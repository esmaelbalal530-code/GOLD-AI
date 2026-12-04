import json
import sqlite3
import os
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler

DB = "gold_ai.db"

def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                time TEXT,
                symbol TEXT,
                action TEXT,
                timeframe TEXT,
                price REAL
            )
        """)

class GoldAI(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"GOLD-AI is running")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/webhook":
            self.send_error(404)
            return

        try:
            size = int(self.headers.get("Content-Length", 0))
            if size <= 0 or size > 10000:
                raise ValueError("Invalid request size")

            data = json.loads(self.rfile.read(size))

            symbol = data.get("symbol", "")
            action = data.get("action", "").upper()
            timeframe = data.get("timeframe", "")

            if symbol not in ("XAUUSD", "OANDA:XAUUSD"):
                raise ValueError("Unsupported symbol")

            if action not in ("BUY", "SELL"):
                raise ValueError("Invalid action")

            price = float(data.get("price", 0))

            if price <= 0:
                raise ValueError("Invalid price")

            with sqlite3.connect(DB) as conn:
                conn.execute(
                    """INSERT INTO signals
                    (time, symbol, action, timeframe, price)
                    VALUES (?, ?, ?, ?, ?)""",
                    (
                        datetime.now(timezone.utc).isoformat(),
                        symbol, action, timeframe, price
                    )
                )

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Signal saved")

        except Exception:
            self.send_error(400, "Invalid signal")

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), GoldAI)
    print("GOLD-AI started")
    server.serve_forever()
