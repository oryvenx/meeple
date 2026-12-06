from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class LoanCreate(BaseModel):
    """Load required field"""

    model_config = ConfigDict(str_strip_whitespace=True)

    borrower_name: str = Field(min_length=1, max_length=80)
    due_at: date | None = None


class LoanResponse(BaseModel):
    """Loan details"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    game_id: int
    borrower_name: str
    borrowed_at: date
    due_at: date
    returned_at: date | None
    is_overdue: bool = False
