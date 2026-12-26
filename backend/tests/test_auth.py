"""
test_auth.py
────────────
Phase 4 tests — user accounts and favourites.

Covers:
  - Registration (happy path, duplicate username, weak password)
  - Login (correct, wrong password, unknown user)
  - Protected routes (with and without token)
  - Password change
  - Favourite teams CRUD
  - Favourite matches CRUD
  - My-teams/matches query

Run with:  pytest tests/test_auth.py -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.main import app
from app.core.config import settings
from app.db.database import get_db
from app.models.team import Team
from app.models.match import Match

engine = create_engine(settings.database_url)


@pytest.fixture()
def db():
    """Rolled-back session per test."""
    conn = engine.connect()
    tx   = conn.begin()
    sess = Session(bind=conn)
    yield sess
    sess.close()
    tx.rollback()
    conn.close()


@pytest.fixture()
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Helpers ──────────────────────────────────────────────────────────────────

def register_and_login(client, username="alice", email="alice@example.com", password="Secret123"):
    """Register a user and return their JWT token."""
    client.post("/api/auth/register", json={
        "username": username, "email": email, "password": password,
    })
    resp = client.post("/api/auth/login", json={
        "username": username, "password": password,
    })
    return resp.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ── Registration tests ────────────────────────────────────────────────────────

class TestRegister:

    def test_register_success(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "bob",
            "email":    "bob@example.com",
            "password": "Password1",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "bob"
        assert "hashed_password" not in data  # never leak the hash

    def test_register_duplicate_username(self, client):
        body = {"username": "carol", "email": "carol@example.com", "password": "Password1"}
        client.post("/api/auth/register", json=body)
        resp = client.post("/api/auth/register", json={**body, "email": "carol2@example.com"})
        assert resp.status_code == 409

    def test_register_duplicate_email(self, client):
        client.post("/api/auth/register", json={
            "username": "dave", "email": "dave@example.com", "password": "Password1"
        })
        resp = client.post("/api/auth/register", json={
            "username": "dave2", "email": "dave@example.com", "password": "Password1"
        })
        assert resp.status_code == 409

    def test_register_weak_password(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "eve", "email": "eve@example.com", "password": "short",
        })
        assert resp.status_code == 422

    def test_register_invalid_username(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "bad user!", "email": "bad@example.com", "password": "Password1",
        })
        assert resp.status_code == 422

    def test_register_invalid_email(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "frank", "email": "not-an-email", "password": "Password1",
        })
        assert resp.status_code == 422


# ── Login tests ───────────────────────────────────────────────────────────────

class TestLogin:

    def test_login_success(self, client):
        client.post("/api/auth/register", json={
            "username": "grace", "email": "grace@example.com", "password": "GracePass1",
        })
        resp = client.post("/api/auth/login", json={
            "username": "grace", "password": "GracePass1",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == "grace"

    def test_login_with_email(self, client):
        """Login should work with email as the username field."""
        client.post("/api/auth/register", json={
            "username": "heidi", "email": "heidi@example.com", "password": "HeidiPass1",
        })
        resp = client.post("/api/auth/login", json={
            "username": "heidi@example.com", "password": "HeidiPass1",
        })
        assert resp.status_code == 200

    def test_login_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "username": "ivan", "email": "ivan@example.com", "password": "IvanPass1",
        })
        resp = client.post("/api/auth/login", json={
            "username": "ivan", "password": "WrongPassword",
        })
        assert resp.status_code == 401

    def test_login_unknown_user(self, client):
        resp = client.post("/api/auth/login", json={
            "username": "ghost", "password": "GhostPass1",
        })
        assert resp.status_code == 401


# ── Protected route tests ─────────────────────────────────────────────────────

class TestProtectedRoutes:

    def test_me_requires_token(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_me_with_valid_token(self, client):
        token = register_and_login(client)
        resp = client.get("/api/auth/me", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["username"] == "alice"

    def test_me_with_invalid_token(self, client):
        resp = client.get("/api/auth/me", headers={"Authorization": "Bearer badtoken"})
        assert resp.status_code == 401

    def test_change_password(self, client):
        token = register_and_login(client, "judy", "judy@example.com", "JudyPass1")
        resp = client.put("/api/auth/me/password",
            headers=auth_headers(token),
            json={"current_password": "JudyPass1", "new_password": "JudyNewPass1"},
        )
        assert resp.status_code == 200
        # Old password should now fail
        old = client.post("/api/auth/login", json={"username": "judy", "password": "JudyPass1"})
        assert old.status_code == 401
        # New password should work
        new = client.post("/api/auth/login", json={"username": "judy", "password": "JudyNewPass1"})
        assert new.status_code == 200

    def test_change_password_wrong_current(self, client):
        token = register_and_login(client, "karl", "karl@example.com", "KarlPass1")
        resp = client.put("/api/auth/me/password",
            headers=auth_headers(token),
            json={"current_password": "WrongCurrent", "new_password": "KarlNewPass1"},
        )
        assert resp.status_code == 400


# ── Favourites tests ──────────────────────────────────────────────────────────

class TestFavouriteTeams:

    def _make_team(self, db) -> Team:
        """Insert a real team row for testing."""
        team = Team(api_id="test-fav-team-001", name="Test FC", short_name="TFC")
        db.add(team)
        db.flush()
        return team

    def test_list_favourites_empty(self, client, db):
        token = register_and_login(client, "liam", "liam@example.com", "LiamPass1")
        resp = client.get("/api/favourites/teams", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    def test_add_favourite_team(self, client, db):
        token = register_and_login(client, "mia", "mia@example.com", "MiaPass1")
        team  = self._make_team(db)
        resp  = client.post(f"/api/favourites/teams/{team.id}", headers=auth_headers(token))
        assert resp.status_code == 201
        assert resp.json()["team_id"] == team.id

    def test_add_duplicate_favourite(self, client, db):
        token = register_and_login(client, "noah", "noah@example.com", "NoahPass1")
        team  = self._make_team(db)
        client.post(f"/api/favourites/teams/{team.id}", headers=auth_headers(token))
        resp = client.post(f"/api/favourites/teams/{team.id}", headers=auth_headers(token))
        assert resp.status_code == 409

    def test_remove_favourite_team(self, client, db):
        token = register_and_login(client, "olivia", "olivia@example.com", "OliviaPass1")
        team  = self._make_team(db)
        client.post(f"/api/favourites/teams/{team.id}", headers=auth_headers(token))
        resp = client.delete(f"/api/favourites/teams/{team.id}", headers=auth_headers(token))
        assert resp.status_code == 204

    def test_remove_nonexistent_favourite(self, client, db):
        token = register_and_login(client, "peter", "peter@example.com", "PeterPass1")
        resp  = client.delete("/api/favourites/teams/9999", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_favourites_requires_auth(self, client):
        resp = client.get("/api/favourites/teams")
        assert resp.status_code == 401


class TestFavouriteMatches:

    def _make_match(self, db) -> Match:
        match = Match(api_id="test-fav-match-001", name="Test Match A vs B", match_state="scheduled")
        db.add(match)
        db.flush()
        return match

    def test_add_and_list_favourite_match(self, client, db):
        token = register_and_login(client, "quinn", "quinn@example.com", "QuinnPass1")
        match = self._make_match(db)
        add   = client.post(f"/api/favourites/matches/{match.id}", headers=auth_headers(token))
        assert add.status_code == 201
        lst = client.get("/api/favourites/matches", headers=auth_headers(token))
        assert lst.json()["count"] == 1

    def test_remove_favourite_match(self, client, db):
        token = register_and_login(client, "rachel", "rachel@example.com", "RachelPass1")
        match = self._make_match(db)
        client.post(f"/api/favourites/matches/{match.id}", headers=auth_headers(token))
        resp = client.delete(f"/api/favourites/matches/{match.id}", headers=auth_headers(token))
        assert resp.status_code == 204


class TestMyTeamsMatches:

    def test_my_teams_matches_empty(self, client, db):
        token = register_and_login(client, "sam", "sam@example.com", "SamPass1")
        resp  = client.get("/api/favourites/my-teams/matches", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["count"] == 0
