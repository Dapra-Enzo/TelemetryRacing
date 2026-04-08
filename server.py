import asyncio, json, mmap, ctypes, os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from dotenv import load_dotenv

load_dotenv()

try:
    from db import get_pool, init_db, insert_session, insert_lap, finalize_lap, batch_insert_telemetry
    DB_ENABLED = True
except ImportError:
    DB_ENABLED = False


# ── AC Shared Memory Structures ───────────────────────────────────────────────

class Vec3(ctypes.Structure):
    _fields_ = [("x", ctypes.c_float), ("y", ctypes.c_float), ("z", ctypes.c_float)]

class ACPhysics(ctypes.Structure):
    _fields_ = [
        ("packetId", ctypes.c_int), ("gas", ctypes.c_float), ("brake", ctypes.c_float),
        ("fuel", ctypes.c_float), ("gear", ctypes.c_int), ("rpms", ctypes.c_int),
        ("steerAngle", ctypes.c_float), ("speedKmh", ctypes.c_float),
        ("velocity", Vec3), ("accG", Vec3),
        ("wheelSlip", ctypes.c_float * 4), ("wheelLoad", ctypes.c_float * 4),
        ("wheelsPressure", ctypes.c_float * 4), ("wheelAngularSpeed", ctypes.c_float * 4),
        ("tyreWear", ctypes.c_float * 4), ("tyreDirtyLevel", ctypes.c_float * 4),
        ("tyreCoreTemperature", ctypes.c_float * 4), ("camberRAD", ctypes.c_float * 4),
        ("suspensionTravel", ctypes.c_float * 4), ("drs", ctypes.c_float),
        ("tc", ctypes.c_float), ("heading", ctypes.c_float), ("pitch", ctypes.c_float),
        ("roll", ctypes.c_float), ("cgHeight", ctypes.c_float),
        ("carDamage", ctypes.c_float * 5), ("numberOfTyresOut", ctypes.c_int),
        ("pitLimiterOn", ctypes.c_int), ("abs", ctypes.c_float),
        ("kersCharge", ctypes.c_float), ("kersInput", ctypes.c_float),
        ("autoShifterOn", ctypes.c_int), ("rideHeight", ctypes.c_float * 2),
        ("turboBoost", ctypes.c_float), ("ballast", ctypes.c_float),
        ("airDensity", ctypes.c_float), ("airTemp", ctypes.c_float),
        ("roadTemp", ctypes.c_float), ("localAngularVelocity", Vec3),
        ("finalFF", ctypes.c_float), ("performanceMeter", ctypes.c_float),
        ("engineBrake", ctypes.c_int), ("ersRecoveryLevel", ctypes.c_int),
        ("ersPowerLevel", ctypes.c_int), ("ersHeatCharging", ctypes.c_int),
        ("ersIsCharging", ctypes.c_int), ("kersCurrentKJ", ctypes.c_float),
        ("drsAvailable", ctypes.c_int), ("drsEnabled", ctypes.c_int),
        ("brakeTemp", ctypes.c_float * 4), ("clutch", ctypes.c_float),
        ("tyreTempI", ctypes.c_float * 4), ("tyreTempM", ctypes.c_float * 4),
        ("tyreTempO", ctypes.c_float * 4), ("isAIControlled", ctypes.c_int),
        ("tyreContactPoint", Vec3 * 4), ("tyreContactNormal", Vec3 * 4),
        ("tyreContactHeading", Vec3 * 4), ("brakeBias", ctypes.c_float),
        ("localVelocity", Vec3),
    ]

class ACGraphics(ctypes.Structure):
    _fields_ = [
        ("packetId", ctypes.c_int), ("status", ctypes.c_int), ("session", ctypes.c_int),
        ("currentTime", ctypes.c_wchar * 15), ("lastTime", ctypes.c_wchar * 15),
        ("bestTime", ctypes.c_wchar * 15), ("split", ctypes.c_wchar * 15),
        ("completedLaps", ctypes.c_int), ("position", ctypes.c_int),
        ("iCurrentTime", ctypes.c_int), ("iLastTime", ctypes.c_int),
        ("iBestTime", ctypes.c_int), ("sessionTimeLeft", ctypes.c_float),
        ("distanceTraveled", ctypes.c_float), ("isInPit", ctypes.c_int),
        ("currentSectorIndex", ctypes.c_int), ("lastSectorTime", ctypes.c_int),
        ("numberOfLaps", ctypes.c_int), ("tyreCompound", ctypes.c_wchar * 33),
        ("replayTimeMultiplier", ctypes.c_float),
        ("normalizedCarPosition", ctypes.c_float), ("carCoordinates", Vec3),
        ("penaltyTime", ctypes.c_float), ("flag", ctypes.c_int),
        ("idealLineOn", ctypes.c_int), ("isInPitLane", ctypes.c_int),
        ("surfaceGrip", ctypes.c_float), ("mandatoryPitDone", ctypes.c_int),
        ("windSpeed", ctypes.c_float), ("windDirection", ctypes.c_float),
    ]

class ACStatic(ctypes.Structure):
    _fields_ = [
        ("smVersion", ctypes.c_wchar * 15), ("acVersion", ctypes.c_wchar * 15),
        ("numberOfSessions", ctypes.c_int), ("numCars", ctypes.c_int),
        ("carModel", ctypes.c_wchar * 33), ("track", ctypes.c_wchar * 33),
        ("playerName", ctypes.c_wchar * 33), ("playerSurname", ctypes.c_wchar * 33),
        ("playerNick", ctypes.c_wchar * 33), ("sectorCount", ctypes.c_int),
        ("maxTorque", ctypes.c_float), ("maxPower", ctypes.c_float),
        ("maxRpm", ctypes.c_int), ("maxFuel", ctypes.c_float),
        ("suspensionMaxTravel", ctypes.c_float * 4), ("tyreRadius", ctypes.c_float * 4),
        ("maxTurboBoost", ctypes.c_float), ("deprecated1", ctypes.c_float),
        ("deprecated2", ctypes.c_float), ("penaltiesEnabled", ctypes.c_int),
        ("aidFuelRate", ctypes.c_float), ("aidTireRate", ctypes.c_float),
        ("aidMechanicalDamage", ctypes.c_float), ("aidAllowTyreBlankets", ctypes.c_int),
        ("aidStability", ctypes.c_float), ("aidAutoClutch", ctypes.c_int),
        ("aidAutoBlip", ctypes.c_int), ("hasDRS", ctypes.c_int),
        ("hasERS", ctypes.c_int), ("hasKERS", ctypes.c_int),
        ("kersMaxJ", ctypes.c_float), ("engineBrakeSettingsCount", ctypes.c_int),
        ("ersPowerControllerCount", ctypes.c_int), ("trackSplineLength", ctypes.c_float),
        ("trackConfiguration", ctypes.c_wchar * 33), ("ersMaxJ", ctypes.c_float),
        ("isTimedRace", ctypes.c_int), ("hasExtraLap", ctypes.c_int),
        ("tyreCompoundsName", ctypes.c_wchar * 33), ("nightSession", ctypes.c_int),
        ("isOnline", ctypes.c_int), ("dryTyresName", ctypes.c_wchar * 33),
        ("wetTyresName", ctypes.c_wchar * 33),
    ]


STATUS = {0: "OFF", 1: "REPLAY", 2: "LIVE", 3: "PAUSE"}
GEAR   = {-1: "R", 0: "N", 1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7"}

# ── DB state machine ──────────────────────────────────────────────────────────

_db = {
    "available":    False,
    "session_id":   None,
    "session_key":  None,   # (car, track, player)
    "lap_id":       None,
    "lap_num":      -1,
    "prev_sector":  -1,
    "sector_times": [None, None, None],
    "telem_buf":    [],     # buffer batch telemetry
}
TELEM_BATCH = 10  # flush tous les 10 points (~500ms à 20fps)


def read_shm() -> dict:
    try:
        pm = mmap.mmap(-1, ctypes.sizeof(ACPhysics),  tagname="acpmf_physics",  access=mmap.ACCESS_READ)
        gm = mmap.mmap(-1, ctypes.sizeof(ACGraphics), tagname="acpmf_graphics", access=mmap.ACCESS_READ)
        sm = mmap.mmap(-1, ctypes.sizeof(ACStatic),   tagname="acpmf_static",   access=mmap.ACCESS_READ)

        def rd(mm, cls):
            mm.seek(0)
            return cls.from_buffer_copy(mm.read(ctypes.sizeof(cls)))

        p = rd(pm, ACPhysics)
        g = rd(gm, ACGraphics)
        s = rd(sm, ACStatic)
        pm.close(); gm.close(); sm.close()

        # Gear fix : affiche N au spawn (vitesse < 2 km/h en 1ère)
        gear_display = "N" if (p.gear == 1 and p.speedKmh < 2.0) else GEAR.get(p.gear, str(p.gear))

        return {
            "status":         STATUS.get(g.status, "OFF"),
            "car":            s.carModel,
            "track":          s.track,
            "player":         f"{s.playerName} {s.playerSurname}".strip(),
            "is_online":      bool(s.isOnline),
            "lap":            g.completedLaps,
            "lap_ms":         g.iCurrentTime,
            "last_lap_ms":    g.iLastTime,
            "best_lap_ms":    g.iBestTime,
            "sector":         g.currentSectorIndex,
            "last_sector_ms": g.lastSectorTime,
            "norm_pos":       round(g.normalizedCarPosition, 5),
            "is_in_pit":      bool(g.isInPit),
            "tyre_compound":  g.tyreCompound,
            "speed":          round(p.speedKmh, 1),
            "gear":           gear_display,
            "gear_int":       p.gear,
            "rpms":           p.rpms,
            "max_rpm":        s.maxRpm,
            "throttle":       round(p.gas, 3),
            "brake":          round(p.brake, 3),
            "clutch":         round(p.clutch, 3),
            "steer":          round(p.steerAngle, 2),
            "fuel":           round(p.fuel, 1),
            "turbo":          round(p.turboBoost, 3),
            "drs":            bool(p.drsEnabled),
            "tc":             round(p.tc, 3),
            "abs":            round(p.abs, 3),
            "g_lat":          round(p.accG.x, 3),
            "g_lon":          round(p.accG.z, 3),
            "pos_x":          round(g.carCoordinates.x, 2),
            "pos_y":          round(g.carCoordinates.y, 2),
            "pos_z":          round(g.carCoordinates.z, 2),
            "air_temp":       round(p.airTemp, 1),
            "road_temp":      round(p.roadTemp, 1),
            "grip":           round(g.surfaceGrip, 3),
            "tyres": [{
                "label":   lb,
                "temp_i":  round(p.tyreTempI[i], 1),
                "temp_m":  round(p.tyreTempM[i], 1),
                "temp_o":  round(p.tyreTempO[i], 1),
                "pressure": round(p.wheelsPressure[i], 2),
                "wear":    round(p.tyreWear[i], 3),
                "slip":    round(p.wheelSlip[i], 3),
                "brake_t": round(p.brakeTemp[i], 1),
            } for i, lb in enumerate(["FL", "FR", "RL", "RR"])],
        }
    except Exception as e:
        return {"status": "OFF", "error": str(e)}


# ── DB recording (non-bloquant) ───────────────────────────────────────────────

async def _db_record(data: dict):
    if not _db["available"]:
        return
    try:
        pool = await get_pool()

        # Session : nouvelle si car/track/player change
        key = (data.get("car", ""), data.get("track", ""), data.get("player", ""))
        if key != _db["session_key"] and all(key):
            sid = await insert_session(pool, key[0], key[1], key[2], data.get("is_online", False))
            _db["session_id"]   = sid
            _db["session_key"]  = key
            _db["lap_id"]       = None
            _db["lap_num"]      = -1
            _db["prev_sector"]  = -1
            _db["sector_times"] = [None, None, None]

        if not _db["session_id"]:
            return

        # Tour : nouveau si completedLaps change
        lap_num = data.get("lap", 0)
        if lap_num != _db["lap_num"]:
            # Finalise le tour précédent
            if _db["lap_id"] is not None:
                await finalize_lap(
                    pool, _db["lap_id"],
                    data.get("last_lap_ms"),
                    *_db["sector_times"],
                )
            lid = await insert_lap(pool, _db["session_id"], lap_num, data.get("tyre_compound", ""))
            _db["lap_id"]       = lid
            _db["lap_num"]      = lap_num
            _db["prev_sector"]  = -1
            _db["sector_times"] = [None, None, None]

        # Secteur : enregistre last_sector_ms quand le secteur change
        curr_sector = data.get("sector", 0)
        if curr_sector != _db["prev_sector"] and _db["prev_sector"] >= 0:
            _db["sector_times"][_db["prev_sector"]] = data.get("last_sector_ms")
        _db["prev_sector"] = curr_sector

        # Télémétrie : buffer → flush par batch de TELEM_BATCH points
        if _db["lap_id"] is not None:
            _db["telem_buf"].append((_db["lap_id"], data["lap_ms"], data))
            if len(_db["telem_buf"]) >= TELEM_BATCH:
                buf = _db["telem_buf"][:]
                _db["telem_buf"].clear()
                await batch_insert_telemetry(pool, buf)

    except Exception as e:
        print(f"[DB] write error: {e}")


# ── App lifecycle ─────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    if DB_ENABLED:
        try:
            await init_db()
            _db["available"] = True
            print("[DB] PostgreSQL connecté")
        except Exception as e:
            print(f"[DB] indisponible : {e}")
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── WebSocket ─────────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = read_shm()
            await websocket.send_text(json.dumps(data))
            if data.get("status") == "LIVE":
                asyncio.create_task(_db_record(data))
            await asyncio.sleep(0.05)
    except (WebSocketDisconnect, Exception):
        pass


# ── REST endpoints ────────────────────────────────────────────────────────────

@app.get("/data")
def get_data():
    return read_shm()


@app.get("/health")
def health():
    return {"ok": True, "db": _db["available"]}


@app.get("/sessions")
async def get_sessions():
    if not _db["available"]:
        return []
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT s.id, s.car, s.track, s.player, s.started_at,
                   COUNT(l.id)          AS lap_count,
                   MIN(l.lap_time_ms)   AS best_lap_ms
            FROM sessions s
            LEFT JOIN laps l ON l.session_id = s.id AND l.lap_time_ms IS NOT NULL
            GROUP BY s.id
            ORDER BY s.started_at DESC
            LIMIT 50
        """)
    return [dict(r) for r in rows]


@app.get("/sessions/{session_id}/laps")
async def get_laps(session_id: int):
    if not _db["available"]:
        return []
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, lap_number, lap_time_ms, s1_ms, s2_ms, s3_ms,
                   tyre_compound, is_valid, finished_at
            FROM laps
            WHERE session_id = $1 AND lap_time_ms IS NOT NULL
            ORDER BY lap_number
        """, session_id)
    return [dict(r) for r in rows]


@app.get("/laps/{lap_id}/telemetry")
async def get_telemetry(lap_id: int):
    if not _db["available"]:
        return []
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT t_ms, speed, rpm, gear, throttle, brake, steer, g_lat, g_lon, pos_x, pos_z
            FROM telemetry
            WHERE lap_id = $1
            ORDER BY t_ms
        """, lap_id)
    return [dict(r) for r in rows]


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
