from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from app.models.game import GameCategory
from app.schemas.loan import LoanResponse


class GameUpdate(BaseModel):
    """Games data. These field can be changed so all of them are not required"""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=120)
    category: GameCategory | None = None
    min_players: int | None = Field(default=None, ge=1, le=20)
    max_players: int | None = Field(default=None, ge=1, le=20)
    playtime_minutes: int | None = Field(default=None, ge=5, le=600)
    min_age: int | None = Field(default=None, ge=3, le=18)
    copies_owned: int | None = Field(default=None, ge=0)


class GameListParams(BaseModel):
    """Filters and pagination options for listing games."""

    search: str | None = None
    category: GameCategory | None = None
    players: int | None = Field(default=None, ge=1, le=20)
    available: bool | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class GameResponse(BaseModel):
    """Game details"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    title: str
    category: GameCategory
    min_players: int
    max_players: int
    playtime_minutes: int
    min_age: int
    copies_owned: int
    copies_available: int
    created_at: datetime
    updated_at: datetime


class GameDetailResponse(GameResponse):
    """Game response with active loans"""

    active_loans: list[LoanResponse] = []


class PaginatedGamesResponse(BaseModel):
    """Paginated list of games"""

    items: list[GameResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
