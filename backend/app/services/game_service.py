import math
from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.exceptions import DomainError
from app.models.game import Game
from app.models.loan import Loan
from app.schemas.game import (
    GameDetailResponse,
    GameListParams,
    GameResponse,
    GameUpdate,
    PaginatedGamesResponse,
)
from app.schemas.loan import LoanResponse


class GameService:
    def __init__(self, db: Session) -> None:
        """Initialize the service"""
        self.db = db

    def _get_active_loan_counts(self) -> dict[int, int]:
        """Return the number of active loans for each game"""
        rows = (
            self.db.query(Loan.game_id, func.count(Loan.id))
            .filter(Loan.returned_at.is_(None))
            .group_by(Loan.game_id)
            .all()
        )
        return dict(rows)

    def _to_game_response(self, game: Game, active_count: int) -> GameResponse:
        """Convert game model to api response"""
        return GameResponse(
            id=game.id,
            sku=game.sku,
            title=game.title,
            category=game.category,
            min_players=game.min_players,
            max_players=game.max_players,
            playtime_minutes=game.playtime_minutes,
            min_age=game.min_age,
            copies_owned=game.copies_owned,
            copies_available=max(0, game.copies_owned - active_count),
            created_at=game.created_at,
            updated_at=game.updated_at,
        )

    def list_games(self, params: GameListParams) -> PaginatedGamesResponse:
        """Return games with pagination"""
        if params.page < 1:
            raise DomainError("page must be at least 1", field="page")
        if params.page_size < 1:
            raise DomainError("page_size must be at least 1", field="page_size")

        query = self.db.query(Game).order_by(Game.title.asc())

        if params.search:
            query = query.filter(Game.title.ilike(f"%{params.search.strip()}%"))
        if params.category:
            query = query.filter(Game.category == params.category)
        if params.players is not None:
            query = query.filter(
                Game.min_players <= params.players,
                Game.max_players >= params.players,
            )

        games = query.all()
        active_counts = self._get_active_loan_counts()

        results = [self._to_game_response(g, active_counts.get(g.id, 0)) for g in games]

        if params.available is True:
            results = [g for g in results if g.copies_available > 0]
        elif params.available is False:
            results = [g for g in results if g.copies_available == 0]

        total = len(results)
        total_pages = max(1, math.ceil(total / params.page_size))
        start = (params.page - 1) * params.page_size
        items = results[start : start + params.page_size]

        return PaginatedGamesResponse(
            items=items,
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
        )

    def get_game_detail(self, game_id: int) -> GameDetailResponse:
        """Return game details and active loans"""
        game = self.db.query(Game).filter(Game.id == game_id).first()
        if not game:
            raise DomainError("Game not found", status_code=404)

        active_loans = (
            self.db.query(Loan)
            .filter(Loan.game_id == game.id, Loan.returned_at.is_(None))
            .order_by(Loan.due_at.asc())
            .all()
        )
        today = date.today()
        loan_dtos = [
            LoanResponse(
                id=loan.id,
                game_id=loan.game_id,
                borrower_name=loan.borrower_name,
                borrowed_at=loan.borrowed_at,
                due_at=loan.due_at,
                returned_at=loan.returned_at,
                is_overdue=loan.due_at < today,
            )
            for loan in active_loans
        ]

        base = self._to_game_response(game, len(active_loans))
        return GameDetailResponse(**base.model_dump(), active_loans=loan_dtos)

    def update_game(self, game_id: int, payload: GameUpdate) -> GameDetailResponse:
        """Update game fields and return details"""
        game = self.db.query(Game).filter(Game.id == game_id).first()
        if not game:
            raise DomainError("Game not found", status_code=404)

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            if value is None:
                raise DomainError(f"{field} cannot be null", field=field)

        new_min = updates.get("min_players", game.min_players)
        new_max = updates.get("max_players", game.max_players)
        if new_max < new_min:
            raise DomainError(
                "max_players must be greater than or equal to min_players",
                field="max_players",
            )

        if "copies_owned" in updates:
            active_count = (
                self.db.query(Loan)
                .filter(Loan.game_id == game.id, Loan.returned_at.is_(None))
                .count()
            )
            if updates["copies_owned"] < active_count:
                raise DomainError(
                    f"copies_owned cannot be less than active loans ({active_count})",
                    field="copies_owned",
                )

        for key, value in updates.items():
            setattr(game, key, value)

        self.db.commit()
        self.db.refresh(game)
        return self.get_game_detail(game.id)
