# 🏏 Live Sports Tracker

A full-stack portfolio web app that shows live cricket scores, match schedules, standings, and player stats — built with **Python / FastAPI / PostgreSQL** on the backend and **HTML / CSS / JavaScript** on the frontend.

---

## ✨ Features

| Feature | Detail |
|---|---|
| **Live scores** | WebSocket push — scores update in the browser without a page refresh |
| **Match schedule** | Upcoming and completed matches with filter tabs |
| **Standings** | Series and tournament points tables |
| **Player stats** | Career batting and bowling stats by format (T20, ODI, Test, IPL) |
| **Search** | Full-text search for players and matches |
| **User accounts** | Register, login, JWT authentication, change password |
| **Favourite teams** | Star teams and see their upcoming matches on My Teams page |
| **Dark / light mode** | Toggleable, persisted across sessions |
| **Mobile-first** | Responsive from 320 px upward |

---

## 🖼️ Screenshots

> Replace these paths after taking screenshots of your running app.
> Recommended: home page, match detail scorecard, login page, my teams page.

| Home — Live Scores | Match Detail — Scorecard |
|---|---|
| `docs/screenshots/home.png` | `docs/screenshots/match.png` |

| Login | My Teams |
|---|---|
| `docs/screenshots/login.png` | `docs/screenshots/my-teams.png` |

---

## 🗂️ Project structure

```
LiveSportsTracker/
├── backend/
│   ├── app/
│   │   ├── api/routes/      ← HTTP + WebSocket route handlers
│   │   ├── core/            ← Config, JWT dependency
│   │   ├── db/              ← SQLAlchemy engine + session
│   │   ├── models/          ← Database table definitions (9 tables)
│   │   ├── schemas/         ← Pydantic request/response shapes
│   │   └── services/        ← Cricket API client, cache, sync, auth, notifier
│   ├── alembic/             ← Database migration scripts
│   ├── tests/               ← 66 pytest tests
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── static/
│   │   ├── css/             ← variables.css, base.css
│   │   └── js/              ← api.js, auth.js, utils.js, nav.js, live.js
│   └── templates/           ← 8 HTML pages
├── .env.example
├── .gitignore
├── Procfile                 ← Railway / Heroku deployment
├── railway.json
└── README.md
```

---

## 🚀 Local setup (Windows)

### Prerequisites

- Python 3.12+ — [python.org/downloads](https://www.python.org/downloads/)
- PostgreSQL 16+ — [postgresql.org/download/windows](https://www.postgresql.org/download/windows/)
- A free CricketData API key — [cricketdata.org](https://cricketdata.org) (100 requests/day)

### 1 — Clone and enter the project

```bash
git clone https://github.com/YOUR_USERNAME/live-sports-tracker.git
cd live-sports-tracker
```

### 2 — Create the database

```powershell
psql -U postgres -c "CREATE DATABASE livesports;"
```

### 3 — Create the virtual environment

```powershell
python -m venv C:\LiveSportsVenv
C:\LiveSportsVenv\Scripts\Activate.ps1
```

> **Note:** The venv is placed at `C:\LiveSportsVenv` to avoid path-with-spaces issues on Windows.

### 4 — Install dependencies

```powershell
cd backend
pip install -r requirements.txt
```

### 5 — Configure environment variables

```powershell
copy ..\env.example .\.env
notepad .env
```

Fill in these values:

```env
CRICKET_API_KEY=your_key_from_cricketdata.org
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5432/livesports
SECRET_KEY=any_long_random_string_here
```

### 6 — Run database migrations

```powershell
# From the backend/ folder with venv active
python -m alembic upgrade head
```

### 7 — Start the server

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Open **http://127.0.0.1:8000** in your browser.

### 8 — Run the tests

```powershell
pytest tests/ -v
```

Expected output: **66 passed**

To run with coverage:

```powershell
pytest tests/ --cov=app --cov-report=term-missing --ignore=tests/test_api_key.py
```

---

## 🌐 API reference

The interactive docs are always available at **http://127.0.0.1:8000/docs**.

### Matches

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/matches/live` | Live matches right now |
| GET | `/api/matches` | All matches (paginated). Filter: `?state=scheduled\|live\|completed` |
| GET | `/api/matches/search?q=India` | Search by team name |
| GET | `/api/matches/{api_id}` | Full scorecard for one match |

### Series

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/series` | All series/tournaments |
| GET | `/api/series/{api_id}` | One series |

### Players

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/players/search?q=Rohit` | Search players by name |
| GET | `/api/players/{api_id}` | Player profile and career stats |

### Auth

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account `{username, email, password}` |
| POST | `/api/auth/login` | Login `{username, password}` → returns JWT |
| GET  | `/api/auth/me` | Current user profile (requires token) |
| PUT  | `/api/auth/me/password` | Change password (requires token) |

### Favourites (all require JWT)

| Method | Endpoint | Description |
|---|---|---|
| GET    | `/api/favourites/teams` | My starred teams |
| POST   | `/api/favourites/teams/{id}` | Star a team |
| DELETE | `/api/favourites/teams/{id}` | Un-star a team |
| GET    | `/api/favourites/matches` | My saved matches |
| POST   | `/api/favourites/matches/{id}` | Save a match |
| DELETE | `/api/favourites/matches/{id}` | Unsave a match |
| GET    | `/api/favourites/my-teams/matches` | Upcoming matches for my teams |

### WebSocket

| Endpoint | Description |
|---|---|
| `ws://host/ws/live` | All live match updates (home page) |
| `ws://host/ws/match/{api_id}` | Updates for one specific match |

---

## ☁️ Deploy to Railway (free)

Railway gives you a free PostgreSQL database and auto-deploys from GitHub.

### 1 — Push your code to GitHub

```powershell
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/live-sports-tracker.git
git push -u origin main
```

### 2 — Create a Railway project

1. Go to **[railway.app](https://railway.app)** and sign up with GitHub
2. Click **New Project → Deploy from GitHub repo**
3. Select your `live-sports-tracker` repository
4. Railway detects the `Procfile` and deploys automatically

### 3 — Add a PostgreSQL database

1. In your Railway project, click **+ New** → **Database** → **Add PostgreSQL**
2. Railway creates the database and sets `DATABASE_URL` automatically

### 4 — Set environment variables

In Railway → your service → **Variables**, add:

```
CRICKET_API_KEY=your_key
SECRET_KEY=your_long_random_secret
DEBUG=False
```

> `DATABASE_URL` is set automatically by Railway when you add PostgreSQL.

### 5 — Deploy

Railway re-deploys on every `git push`. The `Procfile` runs migrations before starting the server, so the database is always up to date.

Your app will be live at a URL like `https://live-sports-tracker-production.up.railway.app`.

---

## 🔑 API quota management

CricketData.org allows **100 API calls per day** on the free plan.

This app minimises usage with a database cache:

| Endpoint | Cache TTL | Calls/day if 1 visitor |
|---|---|---|
| Live scores | 60 seconds | max 1,440 → capped to 100 by daily limit |
| Match schedule | 10 minutes | ~6 |
| Series list | 1 hour | ~1 |
| Player stats | 24 hours | ~1 |

**In practice:** the WebSocket ticker makes 1 call per 60 seconds only when at least one browser tab is open. Outside match hours there are no live matches so the response is empty and cached. A typical day uses 20–40 calls.

---

## 🛡️ Security notes

- Passwords hashed with **bcrypt** — never stored or logged in plain text
- JWT tokens expire after **30 minutes**
- All API secrets in `.env` — never in code or Git
- Input validated by **Pydantic** before touching the database
- SQL injection impossible — all queries use **SQLAlchemy ORM**

---

## 📋 Tech stack

| Layer | Technology |
|---|---|
| Backend framework | FastAPI 0.168 |
| Language | Python 3.12 |
| Database | PostgreSQL 19 |
| ORM | SQLAlchemy 2.1 |
| Migrations | Alembic |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| HTTP client | httpx |
| Real-time | WebSockets (built into FastAPI) |
| Frontend | Vanilla HTML / CSS / JavaScript (ES modules) |
| Fonts | Inter (Google Fonts) |
| Sports data | CricketData.org API (cricapi.com/v1) |
| Tests | pytest + pytest-cov (66 tests) |

---

## 📄 Licence

MIT — free to use, modify and distribute.
