"""
Import all models here so that:
1. Alembic can discover them when generating migrations.
2. SQLAlchemy resolves all relationships correctly.

Add every new model file to this list as you create it.
"""

from app.models.user import User
from app.models.team import Team
from app.models.player import Player
from app.models.series import Series
from app.models.match import Match
from app.models.innings import Innings
from app.models.favourite import FavouriteTeam, FavouriteMatch
from app.models.cache import ApiCache

__all__ = [
    "User",
    "Team",
    "Player",
    "Series",
    "Match",
    "Innings",
    "FavouriteTeam",
    "FavouriteMatch",
    "ApiCache",
]
