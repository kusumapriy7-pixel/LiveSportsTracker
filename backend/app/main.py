"""
main.py
───────
FastAPI application entry point.
Registers all routers, middleware, serves the frontend,
and manages the live-score background ticker.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from app.core.config import settings
from app.api.routes import matches, series, players, auth, favourites, websocket
from app.services.notifier import ticker

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR     = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"
TEMPLATES    = FRONTEND_DIR / "templates"
STATIC       = FRONTEND_DIR / "static"


# ── Lifespan — start/stop background tasks ───────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Code before `yield` runs at startup.
    Code after  `yield` runs at shutdown.
    The ticker polls the cricket API every 60 s and pushes
    score changes to all connected WebSocket clients.
    """
    ticker.start()
    yield
    ticker.stop()


# ── Create app ────────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    description="Live cricket scores, schedules, standings and player stats.",
    version="0.6.0",
    debug=settings.debug,
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API + WebSocket routes ────────────────────────────────────────────────────
app.include_router(auth.router,       prefix="/api/auth",       tags=["auth"])
app.include_router(matches.router,    prefix="/api/matches",    tags=["matches"])
app.include_router(series.router,     prefix="/api/series",     tags=["series"])
app.include_router(players.router,    prefix="/api/players",    tags=["players"])
app.include_router(favourites.router, prefix="/api/favourites", tags=["favourites"])
app.include_router(websocket.router,  tags=["live"])

# ── Static assets ─────────────────────────────────────────────────────────────
if STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

# ── HTML pages ────────────────────────────────────────────────────────────────
def _html(name: str) -> FileResponse:
    return FileResponse(str(TEMPLATES / name))

@app.get("/",               include_in_schema=False)
def home():       return _html("index.html")

@app.get("/index.html",     include_in_schema=False)
def home2():      return _html("index.html")

@app.get("/match.html",     include_in_schema=False)
def match():      return _html("match.html")

@app.get("/schedule.html",  include_in_schema=False)
def schedule():   return _html("schedule.html")

@app.get("/standings.html", include_in_schema=False)
def standings():  return _html("standings.html")

@app.get("/player.html",    include_in_schema=False)
def player():     return _html("player.html")

@app.get("/search.html",    include_in_schema=False)
def search():     return _html("search.html")

@app.get("/login.html",     include_in_schema=False)
def login():      return _html("login.html")

@app.get("/my-teams.html",  include_in_schema=False)
def my_teams():   return _html("my-teams.html")

# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["health"])
async def health_check():
    return {
        "status":  "ok",
        "app":     settings.app_name,
        "version": "0.6.0",
        "ws_clients": ticker._running,
    }
