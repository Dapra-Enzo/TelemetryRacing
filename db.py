# Module de gestion de la base de données PostgreSQL pour la télémétrie.
# Fournit la connexion poolée, l'initialisation du schéma et toutes
# les fonctions d'insertion/mise à jour utilisées par le serveur.

import asyncpg, os, json
from dotenv import load_dotenv

load_dotenv()

# Pool de connexions global — initialisé une seule fois au premier appel à get_pool()
_pool = None


async def get_pool() -> asyncpg.Pool:
    """
    Fonction qui retourne le pool de connexions PostgreSQL (singleton).

    Crée le pool lors du premier appel en utilisant les variables d'environnement
    POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD.
    Les appels suivants retournent le pool existant sans recréer de connexion.
    """
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DB", "telemetry"),
            user=os.getenv("POSTGRES_USER", "telemetry_user"),
            password=os.getenv("POSTGRES_PASSWORD"),
            min_size=2,   # Nombre minimum de connexions maintenues ouvertes
            max_size=10,  # Nombre maximum de connexions simultanées
            command_timeout=10,  # Timeout des requêtes en secondes
        )
    return _pool


async def init_db():
    """
    Fonction qui initialise le schéma de la base de données.

    Crée les trois tables principales si elles n'existent pas encore :
    - sessions : une session par combinaison voiture/circuit/joueur
    - laps     : un tour par session avec temps et secteurs
    - telemetry: points de télémétrie horodatés par tour

    Crée également les index nécessaires pour les requêtes fréquentes.
    Appelée au démarrage du serveur via le lifespan FastAPI.
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id          SERIAL PRIMARY KEY,
                started_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),  -- Date/heure de début de session
                car         TEXT,                                -- Modèle de voiture
                track       TEXT,                                -- Nom du circuit
                player      TEXT,                                -- Nom du joueur
                is_online   BOOLEAN DEFAULT FALSE                -- Session multijoueur ou solo
            );

            CREATE TABLE IF NOT EXISTS laps (
                id            SERIAL PRIMARY KEY,
                session_id    INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                lap_number    INTEGER NOT NULL,          -- Numéro du tour dans la session
                lap_time_ms   INTEGER,                   -- Temps total du tour en millisecondes (NULL si non finalisé)
                s1_ms         INTEGER,                   -- Temps du secteur 1 en millisecondes
                s2_ms         INTEGER,                   -- Temps du secteur 2 en millisecondes
                s3_ms         INTEGER,                   -- Temps du secteur 3 en millisecondes
                tyre_compound TEXT,                      -- Composé de pneu utilisé sur ce tour
                is_valid      BOOLEAN DEFAULT TRUE,      -- Tour valide (pas de coupure de piste)
                finished_at   TIMESTAMPTZ DEFAULT NOW()  -- Date/heure de fin du tour
            );

            CREATE TABLE IF NOT EXISTS telemetry (
                id         BIGSERIAL PRIMARY KEY,
                lap_id     INTEGER NOT NULL REFERENCES laps(id) ON DELETE CASCADE,
                t_ms       INTEGER NOT NULL,   -- Temps dans le tour en millisecondes
                speed      REAL,              -- Vitesse en km/h
                rpm        INTEGER,           -- Régime moteur en tr/min
                gear       SMALLINT,          -- Rapport engagé (-1=R, 0=N, 1-7)
                throttle   REAL,              -- Accélérateur (0.0 à 1.0)
                brake      REAL,              -- Frein (0.0 à 1.0)
                steer      REAL,              -- Angle de braquage en degrés
                g_lat      REAL,              -- Accélération latérale en G
                g_lon      REAL,              -- Accélération longitudinale en G
                pos_x      REAL,              -- Coordonnée X dans le monde
                pos_z      REAL,              -- Coordonnée Z dans le monde (profondeur)
                fuel       REAL,              -- Carburant restant en litres
                tyres      JSONB              -- État des 4 pneus (températures, usure, pression)
            );

            -- Index pour accélérer les requêtes de télémétrie par tour et par temps
            CREATE INDEX IF NOT EXISTS idx_telem_lap  ON telemetry(lap_id, t_ms);
            -- Index pour accélérer les requêtes de tours par session
            CREATE INDEX IF NOT EXISTS idx_laps_sess  ON laps(session_id);
        """)


async def insert_session(pool, car, track, player, is_online) -> int:
    """
    Fonction qui insère une nouvelle session en base et retourne son identifiant.

    Une nouvelle session est créée à chaque changement de voiture, circuit ou joueur.
    Retourne l'ID auto-généré de la session créée.
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO sessions (car, track, player, is_online) VALUES ($1,$2,$3,$4) RETURNING id",
            car, track, player, is_online,
        )
        return row["id"]


async def insert_lap(pool, session_id, lap_number, tyre_compound) -> int:
    """
    Fonction qui insère un nouveau tour en base et retourne son identifiant.

    Le tour est créé sans temps (lap_time_ms=NULL) et sera finalisé
    à la fin du tour via finalize_lap().
    Retourne l'ID auto-généré du tour créé.
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO laps (session_id, lap_number, tyre_compound) VALUES ($1,$2,$3) RETURNING id",
            session_id, lap_number, tyre_compound,
        )
        return row["id"]


async def finalize_lap(pool, lap_id, lap_time_ms, s1_ms, s2_ms, s3_ms):
    """
    Fonction qui finalise un tour en enregistrant son temps total et ses temps par secteur.

    Appelée dès qu'un nouveau tour est détecté, pour clore le tour précédent
    avec les données collectées pendant celui-ci (last_lap_ms et sector_times).
    Met également à jour le timestamp finished_at.
    """
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE laps SET lap_time_ms=$1, s1_ms=$2, s2_ms=$3, s3_ms=$4, finished_at=NOW() WHERE id=$5",
            lap_time_ms, s1_ms, s2_ms, s3_ms, lap_id,
        )


async def insert_telemetry(pool, lap_id, t_ms, data):
    """
    Fonction qui insère un point de télémétrie individuel en base.

    Note : cette fonction n'est pas utilisée en production (remplacée par
    batch_insert_telemetry pour de meilleures performances), mais peut être
    utile pour des insertions unitaires ou du débogage.
    """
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
    """
    Fonction qui insère un lot de points de télémétrie en une seule requête groupée.

    Reçoit une liste de tuples (lap_id, t_ms, data) accumulés dans le buffer
    du serveur, et les insère en base via executemany() pour minimiser
    le nombre d'aller-retours avec PostgreSQL.

    Paramètre rows : liste de tuples (lap_id, t_ms, dict_données_télémétrie)
    """
    # Transformation du buffer en liste de tuples prêts pour executemany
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
        # INSERT groupé : une seule requête pour tous les points du buffer
        await conn.executemany("""
            INSERT INTO telemetry
              (lap_id, t_ms, speed, rpm, gear, throttle, brake, steer,
               g_lat, g_lon, pos_x, pos_z, fuel, tyres)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
        """, records)
