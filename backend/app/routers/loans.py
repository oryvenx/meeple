from fastapi import APIRouter, Depends
from app.dependencies import get_loan_service
from app.schemas.loan import LoanResponse
from app.services.loan_service import LoanService

router = APIRouter(prefix="/api/loans", tags=["loans"])


@router.post("/{loan_id}/return", response_model=LoanResponse)
def return_loan(
    loan_id: int,
    service: LoanService = Depends(get_loan_service),
):
    return service.return_loan(loan_id)
