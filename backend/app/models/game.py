import enum
from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class GameCategory(str, enum.Enum):
    strategy = "strategy"
    family = "family"
    party = "party"
    cooperative = "cooperative"
    card = "card"


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sku: Mapped[str] = mapped_column(String(8), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[GameCategory] = mapped_column(
        Enum(GameCategory, name="game_category"), nullable=False
    )
    min_players: Mapped[int] = mapped_column(Integer, nullable=False)
    max_players: Mapped[int] = mapped_column(Integer, nullable=False)
    playtime_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    min_age: Mapped[int] = mapped_column(Integer, nullable=False)
    copies_owned: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    loans: Mapped[list["Loan"]] = relationship("Loan", back_populates="game")

    __table_args__ = (
        CheckConstraint(
            "min_players >= 1 AND min_players <= 20", name="ck_games_min_players"
        ),
        CheckConstraint(
            "max_players >= 1 AND max_players <= 20", name="ck_games_max_players"
        ),
        CheckConstraint("max_players >= min_players", name="ck_games_players_range"),
        CheckConstraint(
            "playtime_minutes >= 5 AND playtime_minutes <= 600",
            name="ck_games_playtime",
        ),
        CheckConstraint("min_age >= 3 AND min_age <= 18", name="ck_games_min_age"),
        CheckConstraint("copies_owned >= 0", name="ck_games_copies_owned"),
    )
