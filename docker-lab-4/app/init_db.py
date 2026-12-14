"""One-shot PostgreSQL schema initialization."""

import time
from db import get_conn

SCHEMA_STATEMENTS = (
    """CREATE TABLE IF NOT EXISTS weather (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        ts TIMESTAMPTZ NOT NULL,
        city TEXT NOT NULL,
        country TEXT NOT NULL,
        temp DOUBLE PRECISION,
        feels_like DOUBLE PRECISION,
        humidity DOUBLE PRECISION,
        wind DOUBLE PRECISION,
        sunrise TEXT,
        sunset TEXT,
        UNIQUE (ts, city, country)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_weather_city_ts ON weather (city, ts DESC)",
)


def main():
    # Retry briefly in case PostgreSQL is still starting.
    last_error = None
    for attempt in range(1, 16):
        try:
            with get_conn() as conn:
                conn.execute("SELECT pg_advisory_xact_lock(424242)")
                for statement in SCHEMA_STATEMENTS:
                    conn.execute(statement)
            print("PostgreSQL schema initialized successfully.", flush=True)
            return
        except Exception as exc:
            last_error = exc
            print(f"Waiting for PostgreSQL ({attempt}/15): {exc}", flush=True)
            time.sleep(2)
    raise RuntimeError("Could not initialize PostgreSQL schema") from last_error


if __name__ == "__main__":
    main()
