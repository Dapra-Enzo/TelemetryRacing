# TelemetryRacing

Dashboard de télémétrie en temps réel pour Assetto Corsa (Windows).  
Lit la shared memory du jeu, stream les données via WebSocket et les persiste en PostgreSQL pour analyse post-session.

---

## Stack

- **Backend** — Python, FastAPI, asyncpg
- **Frontend** — Vue 3, Vue Router, Chart.js, Vite
- **Base de données** — PostgreSQL 16
- **Déploiement** — Docker / docker-compose

---

## Prérequis

- Assetto Corsa lancé sur Windows
- Python 3.11+
- Node.js 18+
- Docker

---

## Configuration

Créer un fichier `.env` à la racine :

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=telemetry
POSTGRES_USER=telemetry_user
POSTGRES_PASSWORD=your_password
```

---

## Lancement (dev)

```bash
# PostgreSQL
docker-compose up postgres

# Backend
python server.py

# Frontend
cd frontend && npm install && npm run dev
```

- Frontend : `http://localhost:5173`
- Backend : `http://localhost:8000`

---

## API

| Route | Description |
|-------|-------------|
| `WS /ws` | Stream télémétrie live (~20fps) |
| `GET /data` | Snapshot instantané |
| `GET /health` | État du serveur + DB |
| `GET /sessions` | 50 dernières sessions |
| `GET /sessions/{id}/laps` | Tours d'une session |
| `GET /laps/{id}/telemetry` | Points de télémétrie d'un tour |

---

> Projet personnel de télémétrie + analyse des statistiques dans un but d'amélioration continue.
