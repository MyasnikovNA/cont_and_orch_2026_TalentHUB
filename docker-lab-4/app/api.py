"""
Flask API for Global Weather Dashboard.
Serves weather data and server time to the frontend.
"""

from flask import Flask, jsonify, render_template
import datetime as dt
from zoneinfo import ZoneInfo
import json
import os
from db import get_conn

# Flask app configuration
app = Flask(__name__, template_folder="templates", static_folder="static")

# Load country metadata (timezone + ISO flag)
COUNTRIES_PATH = os.path.join(os.path.dirname(__file__), "static", "countries.json")
with open(COUNTRIES_PATH, "r", encoding="utf-8") as f:
    COUNTRIES = json.load(f)


@app.get("/health")
def health():
    """Return healthy only when the application can reach PostgreSQL."""
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
        return jsonify({"status": "ok", "database": "ok"}), 200
    except Exception:
        app.logger.exception("Database healthcheck failed")
        return jsonify({"status": "error", "database": "unavailable"}), 503


@app.get("/")
def index():
    """Render dashboard page with initial server time."""
    now = dt.datetime.now(ZoneInfo("Europe/Berlin"))
    return render_template(
        "index.html",
        current_date=now.strftime("%d %B %Y"),
        server_time=now.strftime("%H:%M:%S"),
        server_location="Munich"
    )


@app.get("/api/weather")
def api_weather():
    """Return the latest collected weather snapshot from PostgreSQL."""
    try:
        with get_conn() as conn:
            rows = conn.execute(
                """SELECT ts, city, country, temp, feels_like, humidity, wind, sunrise, sunset
                   FROM weather ORDER BY country, city"""
            ).fetchall()
        results = []
        for row in rows:
            country_meta = COUNTRIES.get(row["country"], {})
            results.append({
                "ts": row["ts"].isoformat() if row["ts"] else None,
                "city": row["city"],
                "country": row["country"],
                "flag": country_meta.get("flag", ""),
                "tz": country_meta.get("tz", "Europe/Berlin"),
                "temp": row["temp"],
                "feels_like": row["feels_like"],
                "humidity": row["humidity"],
                "wind": row["wind"],
                "sunrise": row["sunrise"],
                "sunset": row["sunset"],
            })
        return jsonify(results)
    except Exception:
        app.logger.exception("Could not load weather data from PostgreSQL")
        return jsonify({"error": "Weather data is temporarily unavailable"}), 503


@app.get("/api/time")
def api_time():
    """Return current system-local time (auto-detected from OS timezone)."""
    try:
        tz = ZoneInfo(dt.datetime.now().astimezone().tzinfo.key)
        location = tz.key.split("/")[-1].replace("_", " ")
    except Exception:
        tz = ZoneInfo("Europe/Berlin")
        location = "Munich"

    now = dt.datetime.now(tz)
    return jsonify({
        "date": now.strftime("%d %B %Y"),
        "time": now.strftime("%H:%M:%S"),
        "location": location
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
