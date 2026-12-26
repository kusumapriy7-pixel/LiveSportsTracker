"""
test_database.py
────────────────
Phase 2 tests — verify every table exists and basic CRUD works.
Run with:  pytest tests/test_database.py -v
"""

import pytest
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import Base
from app.models import User, Team, Player, Series, Match, Innings, FavouriteTeam, FavouriteMatch, ApiCache


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    """Real database engine using the .env DATABASE_URL."""
    return create_engine(settings.database_url, pool_pre_ping=True)


@pytest.fixture(scope="module")
def db(engine):
    """A database session for the test module; rolls back after all tests."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


# ── Table existence tests ────────────────────────────────────────────────────

EXPECTED_TABLES = [
    "users", "teams", "players", "series",
    "matches", "innings", "favourite_teams",
    "favourite_matches", "api_cache",
]

@pytest.mark.parametrize("table_name", EXPECTED_TABLES)
def test_table_exists(engine, table_name):
    """Every model table must exist in the database."""
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert table_name in tables, f"Table '{table_name}' not found in database"


# ── Basic write/read tests ───────────────────────────────────────────────────

def test_create_user(db):
    """Can insert and retrieve a user row."""
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="$2b$12$fakehashfortest",
    )
    db.add(user)
    db.flush()   # sends INSERT but doesn't commit (rollback cleans up)
    assert user.id is not None
    found = db.query(User).filter_by(username="testuser").first()
    assert found is not None
    assert found.email == "test@example.com"


def test_create_team(db):
    """Can insert and retrieve a team row."""
    team = Team(
        api_id="team_mi_001",
        name="Mumbai Indians",
        short_name="MI",
        country="India",
        team_type="franchise",
    )
    db.add(team)
    db.flush()
    assert team.id is not None
    found = db.query(Team).filter_by(api_id="team_mi_001").first()
    assert found.name == "Mumbai Indians"


def test_create_series(db):
    """Can insert and retrieve a series row."""
    series = Series(
        api_id="series_ipl_2024",
        name="Indian Premier League 2024",
        series_type="league",
    )
    db.add(series)
    db.flush()
    assert series.id is not None


def test_create_match_linked_to_series(db):
    """Can create a match linked to a series."""
    series = db.query(Series).filter_by(api_id="series_ipl_2024").first()
    team   = db.query(Team).filter_by(api_id="team_mi_001").first()

    match = Match(
        api_id="match_001_test",
        name="Mumbai Indians vs Chennai Super Kings",
        match_type="t20",
        match_state="scheduled",
        series_id=series.id,
        team1_id=team.id,
    )
    db.add(match)
    db.flush()
    assert match.id is not None
    assert match.series_id == series.id


def test_create_api_cache(db):
    """Can insert and retrieve a cache entry."""
    # Use a test-only key so it never collides with real cached data
    test_key = "test_cache_key_phase2"
    entry = ApiCache(
        cache_key=test_key,
        response_data={"status": "success", "data": []},
        ttl_seconds=60,
    )
    db.add(entry)
    db.flush()
    found = db.query(ApiCache).filter_by(cache_key=test_key).first()
    assert found is not None
    assert found.response_data["status"] == "success"


def test_user_unique_constraint(db):
    """Inserting a duplicate username must raise an error."""
    db.add(User(
        username="testuser",   # same as test_create_user
        email="other@example.com",
        hashed_password="hash",
    ))
    with pytest.raises(Exception):   # IntegrityError from the unique constraint
        db.flush()
    db.rollback()   # clean up the failed state so other tests can continue
