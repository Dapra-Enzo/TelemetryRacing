# Serveur principal de télémétrie Assetto Corsa
# Lit la mémoire partagée du jeu, diffuse les données via WebSocket
# et enregistre les sessions/tours/télémétrie en base de données PostgreSQL.

import asyncio, json, mmap, ctypes, os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from dotenv import load_dotenv

load_dotenv()

# Tentative d'import du module base de données — désactivé si absent
try:
    from db import get_pool, init_db, insert_session, insert_lap, finalize_lap, batch_insert_telemetry
    DB_ENABLED = True
except ImportError:
    DB_ENABLED = False


# ── Structures mémoire partagée Assetto Corsa ─────────────────────────────────
# Ces classes mappent directement les blocs mémoire exposés par AC via Windows
# shared memory (mmap). L'ordre et le type des champs doivent correspondre
# exactement à la définition officielle du SDK d'Assetto Corsa.

class Vec3(ctypes.Structure):
    """Vecteur 3D utilisé pour les coordonnées de position, vitesse et accélération."""
    _fields_ = [("x", ctypes.c_float), ("y", ctypes.c_float), ("z", ctypes.c_float)]

class ACPhysics(ctypes.Structure):
    """
    Structure physique d'Assetto Corsa (bloc mémoire 'acpmf_physics').
    Contient toutes les données temps-réel de la voiture :
    entrées pilote, état des pneus, moteur, aides électroniques, etc.
    """
    _fields_ = [
        ("packetId",              ctypes.c_int),          # Identifiant du paquet (incrémenté à chaque mise à jour)
        ("gas",                   ctypes.c_float),         # Position accélérateur (0.0 à 1.0)
        ("brake",                 ctypes.c_float),         # Position frein (0.0 à 1.0)
        ("fuel",                  ctypes.c_float),         # Carburant restant en litres
        ("gear",                  ctypes.c_int),           # Rapport engagé (-1=R, 0=N, 1-7=vitesses)
        ("rpms",                  ctypes.c_int),           # Régime moteur en tr/min
        ("steerAngle",            ctypes.c_float),         # Angle de braquage en degrés
        ("speedKmh",              ctypes.c_float),         # Vitesse en km/h
        ("velocity",              Vec3),                   # Vecteur vitesse en m/s
        ("accG",                  Vec3),                   # Accélération en G (x=latérale, z=longitudinale)
        ("wheelSlip",             ctypes.c_float * 4),     # Glissement des roues (FL/FR/RL/RR)
        ("wheelLoad",             ctypes.c_float * 4),     # Charge sur chaque roue en N
        ("wheelsPressure",        ctypes.c_float * 4),     # Pression des pneus en PSI
        ("wheelAngularSpeed",     ctypes.c_float * 4),     # Vitesse angulaire des roues en rad/s
        ("tyreWear",              ctypes.c_float * 4),     # Usure des pneus (0.0=neuf, 1.0=usé)
        ("tyreDirtyLevel",        ctypes.c_float * 4),     # Niveau de saleté des pneus
        ("tyreCoreTemperature",   ctypes.c_float * 4),     # Température interne des pneus en °C
        ("camberRAD",             ctypes.c_float * 4),     # Carrossage des roues en radians
        ("suspensionTravel",      ctypes.c_float * 4),     # Débattement des suspensions
        ("drs",                   ctypes.c_float),         # État du DRS (0=fermé, 1=ouvert)
        ("tc",                    ctypes.c_float),         # Niveau d'intervention du contrôle de traction
        ("heading",               ctypes.c_float),         # Cap de la voiture en radians
        ("pitch",                 ctypes.c_float),         # Tangage (avant/arrière)
        ("roll",                  ctypes.c_float),         # Roulis (gauche/droite)
        ("cgHeight",              ctypes.c_float),         # Hauteur du centre de gravité
        ("carDamage",             ctypes.c_float * 5),     # Dommages par zone (avant, arr, gauche, droite, centre)
        ("numberOfTyresOut",      ctypes.c_int),           # Nombre de roues hors piste
        ("pitLimiterOn",          ctypes.c_int),           # Limiteur de vitesse en pit actif
        ("abs",                   ctypes.c_float),         # Niveau d'intervention de l'ABS
        ("kersCharge",            ctypes.c_float),         # Charge KERS en %
        ("kersInput",             ctypes.c_float),         # Entrée KERS active
        ("autoShifterOn",         ctypes.c_int),           # Boîte automatique activée
        ("rideHeight",            ctypes.c_float * 2),     # Hauteur de caisse avant/arrière
        ("turboBoost",            ctypes.c_float),         # Pression du turbo
        ("ballast",               ctypes.c_float),         # Lest additionnel en kg
        ("airDensity",            ctypes.c_float),         # Densité de l'air
        ("airTemp",               ctypes.c_float),         # Température de l'air en °C
        ("roadTemp",              ctypes.c_float),         # Température de la piste en °C
        ("localAngularVelocity",  Vec3),                   # Vitesse angulaire locale
        ("finalFF",               ctypes.c_float),         # Force finale du retour de force
        ("performanceMeter",      ctypes.c_float),         # Indicateur de performance
        ("engineBrake",           ctypes.c_int),           # Niveau de frein moteur
        ("ersRecoveryLevel",      ctypes.c_int),           # Niveau de récupération ERS
        ("ersPowerLevel",         ctypes.c_int),           # Niveau de puissance ERS
        ("ersHeatCharging",       ctypes.c_int),           # Chargement thermique ERS
        ("ersIsCharging",         ctypes.c_int),           # ERS en charge
        ("kersCurrentKJ",         ctypes.c_float),         # Énergie KERS disponible en kJ
        ("drsAvailable",          ctypes.c_int),           # DRS disponible (zone DRS)
        ("drsEnabled",            ctypes.c_int),           # DRS activé par le pilote
        ("brakeTemp",             ctypes.c_float * 4),     # Température des disques de frein en °C
        ("clutch",                ctypes.c_float),         # Position de l'embrayage (0.0 à 1.0)
        ("tyreTempI",             ctypes.c_float * 4),     # Température intérieure des pneus en °C
        ("tyreTempM",             ctypes.c_float * 4),     # Température médiane des pneus en °C
        ("tyreTempO",             ctypes.c_float * 4),     # Température extérieure des pneus en °C
        ("isAIControlled",        ctypes.c_int),           # Voiture contrôlée par l'IA
        ("tyreContactPoint",      Vec3 * 4),               # Points de contact des pneus avec la piste
        ("tyreContactNormal",     Vec3 * 4),               # Normales au point de contact des pneus
        ("tyreContactHeading",    Vec3 * 4),               # Direction de contact des pneus
        ("brakeBias",             ctypes.c_float),         # Répartition de freinage avant/arrière
        ("localVelocity",         Vec3),                   # Vitesse locale dans le repère de la voiture
    ]

class ACGraphics(ctypes.Structure):
    """
    Structure graphique d'Assetto Corsa (bloc mémoire 'acpmf_graphics').
    Contient les données de session : tours, secteurs, position sur le circuit, etc.
    """
    _fields_ = [
        ("packetId",              ctypes.c_int),           # Identifiant du paquet
        ("status",                ctypes.c_int),           # État du jeu (0=OFF, 1=REPLAY, 2=LIVE, 3=PAUSE)
        ("session",               ctypes.c_int),           # Type de session (course, qualif, etc.)
        ("currentTime",           ctypes.c_wchar * 15),    # Temps du tour en cours (format string)
        ("lastTime",              ctypes.c_wchar * 15),    # Temps du dernier tour (format string)
        ("bestTime",              ctypes.c_wchar * 15),    # Meilleur temps de la session (format string)
        ("split",                 ctypes.c_wchar * 15),    # Temps de split
        ("completedLaps",         ctypes.c_int),           # Nombre de tours complétés
        ("position",              ctypes.c_int),           # Position en course
        ("iCurrentTime",          ctypes.c_int),           # Temps du tour en cours en millisecondes
        ("iLastTime",             ctypes.c_int),           # Temps du dernier tour en millisecondes
        ("iBestTime",             ctypes.c_int),           # Meilleur temps en millisecondes
        ("sessionTimeLeft",       ctypes.c_float),         # Temps restant en session
        ("distanceTraveled",      ctypes.c_float),         # Distance parcourue en mètres
        ("isInPit",               ctypes.c_int),           # Voiture dans les stands
        ("currentSectorIndex",    ctypes.c_int),           # Index du secteur actuel (0, 1 ou 2)
        ("lastSectorTime",        ctypes.c_int),           # Temps du dernier secteur en millisecondes
        ("numberOfLaps",          ctypes.c_int),           # Nombre de tours de la session
        ("tyreCompound",          ctypes.c_wchar * 33),    # Nom du composé de pneu utilisé
        ("replayTimeMultiplier",  ctypes.c_float),         # Multiplicateur de vitesse du replay
        ("normalizedCarPosition", ctypes.c_float),         # Position normalisée sur le circuit (0.0 à 1.0)
        ("carCoordinates",        Vec3),                   # Coordonnées 3D de la voiture dans le monde
        ("penaltyTime",           ctypes.c_float),         # Temps de pénalité en secondes
        ("flag",                  ctypes.c_int),           # Drapeau actuel affiché
        ("idealLineOn",           ctypes.c_int),           # Ligne idéale affichée
        ("isInPitLane",           ctypes.c_int),           # Voiture dans la voie des stands
        ("surfaceGrip",           ctypes.c_float),         # Niveau d'adhérence de la piste
        ("mandatoryPitDone",      ctypes.c_int),           # Arrêt au stand obligatoire effectué
        ("windSpeed",             ctypes.c_float),         # Vitesse du vent en m/s
        ("windDirection",         ctypes.c_float),         # Direction du vent en radians
    ]

class ACStatic(ctypes.Structure):
    """
    Structure statique d'Assetto Corsa (bloc mémoire 'acpmf_static').
    Contient les informations fixes de session : voiture, circuit, joueur, capacités, etc.
    Ces données ne changent pas pendant une session.
    """
    _fields_ = [
        ("smVersion",                 ctypes.c_wchar * 15),  # Version de la shared memory
        ("acVersion",                 ctypes.c_wchar * 15),  # Version d'Assetto Corsa
        ("numberOfSessions",          ctypes.c_int),          # Nombre de sessions
        ("numCars",                   ctypes.c_int),          # Nombre de voitures en piste
        ("carModel",                  ctypes.c_wchar * 33),   # Modèle de la voiture (identifiant)
        ("track",                     ctypes.c_wchar * 33),   # Nom du circuit
        ("playerName",                ctypes.c_wchar * 33),   # Prénom du joueur
        ("playerSurname",             ctypes.c_wchar * 33),   # Nom du joueur
        ("playerNick",                ctypes.c_wchar * 33),   # Pseudo du joueur
        ("sectorCount",               ctypes.c_int),          # Nombre de secteurs sur le circuit
        ("maxTorque",                 ctypes.c_float),         # Couple moteur maximum en Nm
        ("maxPower",                  ctypes.c_float),         # Puissance maximum en W
        ("maxRpm",                    ctypes.c_int),           # Régime maximum en tr/min
        ("maxFuel",                   ctypes.c_float),         # Capacité du réservoir en litres
        ("suspensionMaxTravel",       ctypes.c_float * 4),    # Débattement maximum des suspensions
        ("tyreRadius",                ctypes.c_float * 4),    # Rayon des pneus en mètres
        ("maxTurboBoost",             ctypes.c_float),         # Pression turbo maximum
        ("deprecated1",               ctypes.c_float),         # Champ déprécié
        ("deprecated2",               ctypes.c_float),         # Champ déprécié
        ("penaltiesEnabled",          ctypes.c_int),           # Pénalités activées
        ("aidFuelRate",               ctypes.c_float),         # Consommation carburant (aide)
        ("aidTireRate",               ctypes.c_float),         # Usure des pneus (aide)
        ("aidMechanicalDamage",       ctypes.c_float),         # Dommages mécaniques (aide)
        ("aidAllowTyreBlankets",      ctypes.c_int),           # Couvertures chauffantes autorisées
        ("aidStability",              ctypes.c_float),         # Aide à la stabilité
        ("aidAutoClutch",             ctypes.c_int),           # Embrayage automatique
        ("aidAutoBlip",               ctypes.c_int),           # Blip automatique
        ("hasDRS",                    ctypes.c_int),           # Voiture équipée du DRS
        ("hasERS",                    ctypes.c_int),           # Voiture équipée de l'ERS
        ("hasKERS",                   ctypes.c_int),           # Voiture équipée du KERS
        ("kersMaxJ",                  ctypes.c_float),         # Énergie KERS maximum en joules
        ("engineBrakeSettingsCount",  ctypes.c_int),           # Nombre de réglages de frein moteur
        ("ersPowerControllerCount",   ctypes.c_int),           # Nombre de modes de puissance ERS
        ("trackSplineLength",         ctypes.c_float),         # Longueur du circuit en mètres
        ("trackConfiguration",        ctypes.c_wchar * 33),   # Configuration du circuit (ex: GP, short)
        ("ersMaxJ",                   ctypes.c_float),         # Énergie ERS maximum en joules
        ("isTimedRace",               ctypes.c_int),           # Course chronométrée (vs nombre de tours)
        ("hasExtraLap",               ctypes.c_int),           # Tour supplémentaire autorisé
        ("tyreCompoundsName",         ctypes.c_wchar * 33),   # Nom des composés de pneus disponibles
        ("nightSession",              ctypes.c_int),           # Session de nuit
        ("isOnline",                  ctypes.c_int),           # Session en ligne (multijoueur)
        ("dryTyresName",              ctypes.c_wchar * 33),   # Nom des pneus secs
        ("wetTyresName",              ctypes.c_wchar * 33),   # Nom des pneus pluie
    ]


# Correspondance état du jeu → libellé lisible
STATUS = {0: "OFF", 1: "REPLAY", 2: "LIVE", 3: "PAUSE"}
# Correspondance rapport de boîte → libellé affiché (R=marche arrière, N=neutre)
GEAR   = {-1: "R", 0: "N", 1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7"}

# ── Machine à états pour l'enregistrement en base ────────────────────────────
# Dictionnaire global qui suit l'état courant de la session, du tour et des secteurs
# afin de détecter les changements et déclencher les insertions en base.
_db = {
    "available":    False,    # True si la connexion PostgreSQL est opérationnelle
    "session_id":   None,     # ID de la session en cours en base
    "session_key":  None,     # Clé d'unicité de session : tuple (voiture, circuit, joueur)
    "lap_id":       None,     # ID du tour en cours en base
    "lap_num":      -1,       # Numéro du tour actuellement suivi
    "prev_sector":  -1,       # Dernier secteur détecté (pour détecter le changement)
    "sector_times": [None, None, None],  # Temps des secteurs du tour courant (en ms)
    "telem_buf":    [],       # Buffer de points de télémétrie avant flush en base
}
# Nombre de points de télémétrie à accumuler avant d'effectuer un INSERT groupé
TELEM_BATCH = 10  # flush tous les 10 points (~500ms à 20fps)


def read_shm() -> dict:
    """
    Fonction qui lit les données de télémétrie depuis la mémoire partagée d'Assetto Corsa.

    Ouvre les trois blocs mémoire du jeu (physics, graphics, static),
    en extrait les données pertinentes et retourne un dictionnaire
    prêt à être sérialisé en JSON et envoyé au frontend.

    Retourne un dict {'status': 'OFF', 'error': ...} en cas d'échec
    (jeu fermé ou mémoire partagée non disponible).
    """
    try:
        # Ouverture des trois blocs de mémoire partagée Windows
        pm = mmap.mmap(-1, ctypes.sizeof(ACPhysics),  tagname="acpmf_physics",  access=mmap.ACCESS_READ)
        gm = mmap.mmap(-1, ctypes.sizeof(ACGraphics), tagname="acpmf_graphics", access=mmap.ACCESS_READ)
        sm = mmap.mmap(-1, ctypes.sizeof(ACStatic),   tagname="acpmf_static",   access=mmap.ACCESS_READ)

        def rd(mm, cls):
            """Fonction qui copie le contenu d'un bloc mémoire dans la structure ctypes correspondante."""
            mm.seek(0)
            return cls.from_buffer_copy(mm.read(ctypes.sizeof(cls)))

        p = rd(pm, ACPhysics)   # Données physiques
        g = rd(gm, ACGraphics)  # Données graphiques / session
        s = rd(sm, ACStatic)    # Données statiques / voiture
        pm.close(); gm.close(); sm.close()

        # Correction de l'affichage du rapport : AC indique la 1ère vitesse au démarrage
        # même à l'arrêt — on affiche N (neutre) tant que la vitesse est < 2 km/h
        gear_display = "N" if (p.gear == 1 and p.speedKmh < 2.0) else GEAR.get(p.gear, str(p.gear))

        return {
            # ── Infos session ──────────────────────────────────────────────
            "status":         STATUS.get(g.status, "OFF"),   # État du jeu
            "car":            s.carModel,                    # Modèle de voiture
            "track":          s.track,                       # Circuit
            "player":         f"{s.playerName} {s.playerSurname}".strip(),  # Nom complet du joueur
            "is_online":      bool(s.isOnline),              # Session multijoueur

            # ── Informations de tour ───────────────────────────────────────
            "lap":            g.completedLaps,               # Numéro du tour courant
            "lap_ms":         g.iCurrentTime,                # Temps du tour en cours en ms
            "last_lap_ms":    g.iLastTime,                   # Temps du dernier tour en ms
            "best_lap_ms":    g.iBestTime,                   # Meilleur temps en ms
            "sector":         g.currentSectorIndex,          # Secteur actuel (0, 1 ou 2)
            "last_sector_ms": g.lastSectorTime,              # Temps du dernier secteur en ms
            "norm_pos":       round(g.normalizedCarPosition, 5),  # Position sur le circuit (0.0→1.0)
            "is_in_pit":      bool(g.isInPit),               # Dans les stands
            "tyre_compound":  g.tyreCompound,                # Composé de pneu

            # ── Entrées pilote et dynamique voiture ────────────────────────
            "speed":          round(p.speedKmh, 1),          # Vitesse en km/h
            "gear":           gear_display,                  # Rapport affiché (R/N/1-7)
            "gear_int":       p.gear,                        # Rapport brut (pour la base)
            "rpms":           p.rpms,                        # Régime moteur
            "max_rpm":        s.maxRpm,                      # Régime maximum de la voiture
            "throttle":       round(p.gas, 3),               # Accélérateur (0.0-1.0)
            "brake":          round(p.brake, 3),             # Frein (0.0-1.0)
            "clutch":         round(p.clutch, 3),            # Embrayage (0.0-1.0)
            "steer":          round(p.steerAngle, 2),        # Angle de braquage en degrés
            "fuel":           round(p.fuel, 1),              # Carburant restant en litres
            "turbo":          round(p.turboBoost, 3),        # Pression turbo
            "drs":            bool(p.drsEnabled),            # DRS activé
            "tc":             round(p.tc, 3),                # Contrôle de traction
            "abs":            round(p.abs, 3),               # ABS

            # ── Accélérations ──────────────────────────────────────────────
            "g_lat":          round(p.accG.x, 3),            # G latéral (gauche/droite)
            "g_lon":          round(p.accG.z, 3),            # G longitudinal (accél/freinage)

            # ── Position GPS dans le monde ─────────────────────────────────
            "pos_x":          round(g.carCoordinates.x, 2),
            "pos_y":          round(g.carCoordinates.y, 2),
            "pos_z":          round(g.carCoordinates.z, 2),

            # ── Conditions météo ───────────────────────────────────────────
            "air_temp":       round(p.airTemp, 1),           # Température air en °C
            "road_temp":      round(p.roadTemp, 1),          # Température piste en °C
            "grip":           round(g.surfaceGrip, 3),       # Adhérence de la piste

            # ── État des quatre pneus (FL/FR/RL/RR) ───────────────────────
            "tyres": [{
                "label":    lb,
                "temp_i":   round(p.tyreTempI[i], 1),        # Température intérieure en °C
                "temp_m":   round(p.tyreTempM[i], 1),        # Température médiane en °C
                "temp_o":   round(p.tyreTempO[i], 1),        # Température extérieure en °C
                "pressure": round(p.wheelsPressure[i], 2),   # Pression en PSI
                "wear":     round(p.tyreWear[i], 3),         # Usure (0.0=neuf, 1.0=usé)
                "slip":     round(p.wheelSlip[i], 3),        # Glissement
                "brake_t":  round(p.brakeTemp[i], 1),        # Température frein en °C
            } for i, lb in enumerate(["FL", "FR", "RL", "RR"])],
        }
    except Exception as e:
        # En cas d'erreur (jeu fermé, mémoire non disponible), retourne un état OFF
        return {"status": "OFF", "error": str(e)}


# ── Enregistrement en base de données (non-bloquant) ─────────────────────────

async def _db_record(data: dict):
    """
    Fonction qui enregistre un point de télémétrie en base de données de manière asynchrone.

    Gère automatiquement :
    - La création d'une nouvelle session si la voiture/circuit/joueur change
    - La création d'un nouveau tour quand completedLaps change
    - La finalisation du tour précédent avec les temps de secteurs
    - L'accumulation des points de télémétrie dans un buffer
    - Le flush groupé (batch INSERT) tous les TELEM_BATCH points

    Ne fait rien si la base de données est indisponible.
    """
    if not _db["available"]:
        return
    try:
        pool = await get_pool()

        # ── Détection de nouvelle session ──────────────────────────────────
        # Une session est considérée nouvelle si la combinaison voiture/circuit/joueur change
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

        # ── Détection de nouveau tour ──────────────────────────────────────
        # Un nouveau tour est détecté quand le compteur de tours complétés change
        lap_num = data.get("lap", 0)
        if lap_num != _db["lap_num"]:
            # Finalise le tour précédent en enregistrant son temps et ses secteurs
            if _db["lap_id"] is not None:
                await finalize_lap(
                    pool, _db["lap_id"],
                    data.get("last_lap_ms"),
                    *_db["sector_times"],
                )
            # Crée l'entrée pour le nouveau tour
            lid = await insert_lap(pool, _db["session_id"], lap_num, data.get("tyre_compound", ""))
            _db["lap_id"]       = lid
            _db["lap_num"]      = lap_num
            _db["prev_sector"]  = -1
            _db["sector_times"] = [None, None, None]

        # ── Détection de changement de secteur ────────────────────────────
        # Enregistre le temps du secteur précédent quand on passe au suivant
        curr_sector = data.get("sector", 0)
        if curr_sector != _db["prev_sector"] and _db["prev_sector"] >= 0:
            _db["sector_times"][_db["prev_sector"]] = data.get("last_sector_ms")
        _db["prev_sector"] = curr_sector

        # ── Buffer de télémétrie avec flush groupé ─────────────────────────
        # Accumule les points dans le buffer et insère en batch pour limiter les requêtes
        if _db["lap_id"] is not None:
            _db["telem_buf"].append((_db["lap_id"], data["lap_ms"], data))
            if len(_db["telem_buf"]) >= TELEM_BATCH:
                buf = _db["telem_buf"][:]
                _db["telem_buf"].clear()
                await batch_insert_telemetry(pool, buf)

    except Exception as e:
        print(f"[DB] write error: {e}")


# ── Cycle de vie de l'application ─────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Fonction qui gère le cycle de vie de l'application FastAPI.

    À l'démarrage : tente d'initialiser la connexion PostgreSQL et de créer
    les tables si elles n'existent pas encore.
    À l'arrêt : libère proprement les ressources (géré par le 'yield').
    """
    if DB_ENABLED:
        try:
            await init_db()
            _db["available"] = True
            print("[DB] PostgreSQL connecté")
        except Exception as e:
            print(f"[DB] indisponible : {e}")
    yield


# Création de l'application FastAPI avec son cycle de vie
app = FastAPI(lifespan=lifespan)

# Autorisation de toutes les origines pour le développement local
# (le frontend Vue tourne sur un port différent du serveur)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Endpoint WebSocket ────────────────────────────────────────────────────────

@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    """
    Fonction qui gère la connexion WebSocket avec le frontend.

    Envoie les données de télémétrie toutes les 50ms (≈20 fps).
    Si le jeu est en mode LIVE, déclenche également l'enregistrement
    en base de données de manière asynchrone (sans bloquer l'envoi).
    La connexion est fermée proprement en cas de déconnexion.
    """
    await websocket.accept()
    try:
        while True:
            data = read_shm()
            # Envoi des données en JSON au client connecté
            await websocket.send_text(json.dumps(data))
            # Enregistrement en base uniquement pendant une session active
            if data.get("status") == "LIVE":
                asyncio.create_task(_db_record(data))
            # Fréquence d'envoi : 20 fps (50ms entre chaque trame)
            await asyncio.sleep(0.05)
    except (WebSocketDisconnect, Exception):
        pass


# ── Endpoints REST ────────────────────────────────────────────────────────────

@app.get("/data")
def get_data():
    """Fonction qui retourne un snapshot unique des données de télémétrie (requête HTTP simple)."""
    return read_shm()


@app.get("/health")
def health():
    """Fonction qui vérifie l'état du serveur et de la connexion à la base de données."""
    return {"ok": True, "db": _db["available"]}


@app.get("/sessions")
async def get_sessions():
    """
    Fonction qui retourne la liste des 50 dernières sessions enregistrées en base.

    Pour chaque session, retourne : voiture, circuit, joueur, date de début,
    nombre de tours valides et meilleur temps au tour.
    """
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
    """
    Fonction qui retourne tous les tours valides d'une session donnée.

    Inclut pour chaque tour : numéro, temps total, temps par secteur,
    composé de pneu utilisé et statut de validité.
    """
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
    """
    Fonction qui retourne tous les points de télémétrie enregistrés pour un tour donné.

    Les données sont triées par temps (t_ms) et incluent : vitesse, régime, rapport,
    entrées pilote (gaz/frein/volant), accélérations G et position GPS.
    Utilisé par le frontend pour afficher les graphiques de comparaison de tours.
    """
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
