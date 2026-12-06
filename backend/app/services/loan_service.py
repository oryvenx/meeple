from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import DomainError
from app.models.game import Game
from app.models.loan import Loan
from app.schemas.loan import LoanCreate, LoanResponse


class LoanService:
    """Handle game loans and returns."""

    def __init__(self, db: Session) -> None:
        """Initialize service"""
        self.db = db

    def lend_game(self, game_id: int, payload: LoanCreate) -> LoanResponse:
        """Create a loan for available game"""
        game = self.db.query(Game).filter(Game.id == game_id).first()
        if not game:
            raise DomainError("Game not found", status_code=404)

        active_count = (
            self.db.query(Loan)
            .filter(Loan.game_id == game.id, Loan.returned_at.is_(None))
            .count()
        )
        if active_count >= game.copies_owned:
            raise DomainError("No available copies to lend", status_code=409)

        today = date.today()
        due_at = payload.due_at or (today + timedelta(days=14))

        if due_at <= today:
            raise DomainError(
                "Due date must be in the future", field="due_at", status_code=422
            )
        if due_at > today + timedelta(days=60):
            raise DomainError(
                "Due date cannot be more than 60 days ahead",
                field="due_at",
                status_code=422,
            )

        loan = Loan(
            game_id=game.id,
            borrower_name=payload.borrower_name,
            borrowed_at=today,
            due_at=due_at,
            returned_at=None,
        )
        self.db.add(loan)
        self.db.commit()
        self.db.refresh(loan)

        return LoanResponse.model_validate(loan)

    def return_loan(self, loan_id: int) -> LoanResponse:
        """Return loan by marking it as returned"""
        loan = self.db.query(Loan).filter(Loan.id == loan_id).first()
        if not loan:
            raise DomainError("Loan not found", status_code=404)

        if loan.returned_at is not None:
            raise DomainError("Loan has already been returned", status_code=409)

        loan.returned_at = date.today()
        self.db.commit()
        self.db.refresh(loan)

        return LoanResponse.model_validate(loan)
