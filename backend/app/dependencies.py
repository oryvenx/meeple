from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.game_service import GameService
from app.services.loan_service import LoanService


def get_game_service(db: Session = Depends(get_db)) -> GameService:
    return GameService(db)


def get_loan_service(db: Session = Depends(get_db)) -> LoanService:
    return LoanService(db)
