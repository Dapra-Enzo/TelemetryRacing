import asyncpg, os, json
from dotenv import load_dotenv

load_dotenv()

_pool = None


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DB", "telemetry"),
            user=os.getenv("POSTGRES_USER", "telemetry_user"),
            password=os.getenv("POSTGRES_PASSWORD"),
            min_size=2,
            max_size=10,
            command_timeout=10,
        )
    return _pool


async def init_db():
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id          SERIAL PRIMARY KEY,
                started_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                car         TEXT,
                track       TEXT,
                player      TEXT,
                is_online   BOOLEAN DEFAULT FALSE
            );

            CREATE TABLE IF NOT EXISTS laps (
                id            SERIAL PRIMARY KEY,
                session_id    INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                lap_number    INTEGER NOT NULL,
                lap_time_ms   INTEGER,
                s1_ms         INTEGER,
                s2_ms         INTEGER,
                s3_ms         INTEGER,
                tyre_compound TEXT,
                is_valid      BOOLEAN DEFAULT TRUE,
                finished_at   TIMESTAMPTZ DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS telemetry (
                id         BIGSERIAL PRIMARY KEY,
                lap_id     INTEGER NOT NULL REFERENCES laps(id) ON DELETE CASCADE,
                t_ms       INTEGER NOT NULL,
                speed      REAL,
                rpm        INTEGER,
                gear       SMALLINT,
                throttle   REAL,
                brake      REAL,
                steer      REAL,
                g_lat      REAL,
                g_lon      REAL,
                pos_x      REAL,
                pos_z      REAL,
                fuel       REAL,
                tyres      JSONB
            );

            CREATE INDEX IF NOT EXISTS idx_telem_lap  ON telemetry(lap_id, t_ms);
            CREATE INDEX IF NOT EXISTS idx_laps_sess  ON laps(session_id);
        """)


async def insert_session(pool, car, track, player, is_online) -> int:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO sessions (car, track, player, is_online) VALUES ($1,$2,$3,$4) RETURNING id",
            car, track, player, is_online,
        )
        return row["id"]


async def insert_lap(pool, session_id, lap_number, tyre_compound) -> int:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO laps (session_id, lap_number, tyre_compound) VALUES ($1,$2,$3) RETURNING id",
            session_id, lap_number, tyre_compound,
        )
        return row["id"]


async def finalize_lap(pool, lap_id, lap_time_ms, s1_ms, s2_ms, s3_ms):
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE laps SET lap_time_ms=$1, s1_ms=$2, s2_ms=$3, s3_ms=$4, finished_at=NOW() WHERE id=$5",
            lap_time_ms, s1_ms, s2_ms, s3_ms, lap_id,
        )


async def insert_telemetry(pool, lap_id, t_ms, data):
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO telemetry
              (lap_id, t_ms, speed, rpm, gear, throttle, brake, steer,
               g_lat, g_lon, pos_x, pos_z, fuel, tyres)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
        """,
            lap_id, t_ms,
            data["speed"], data["rpms"], int(data.get("gear_int", 0)),
            data["throttle"], data["brake"], data["steer"],
            data["g_lat"], data["g_lon"], data["pos_x"], data["pos_z"],
            data["fuel"], json.dumps(data.get("tyres", [])),
        )


async def batch_insert_telemetry(pool, rows: list):
    """rows = liste de tuples (lap_id, t_ms, data)"""
    records = [
        (
            lap_id, t_ms,
            d["speed"], d["rpms"], int(d.get("gear_int", 0)),
            d["throttle"], d["brake"], d["steer"],
            d["g_lat"], d["g_lon"], d["pos_x"], d["pos_z"],
            d["fuel"], json.dumps(d.get("tyres", [])),
        )
        for lap_id, t_ms, d in rows
    ]
    async with pool.acquire() as conn:
        await conn.executemany("""
            INSERT INTO telemetry
              (lap_id, t_ms, speed, rpm, gear, throttle, brake, steer,
               g_lat, g_lon, pos_x, pos_z, fuel, tyres)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
        """, records)
