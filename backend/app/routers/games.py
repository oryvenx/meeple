from fastapi import APIRouter, Depends
from app.dependencies import get_game_service, get_loan_service
from app.schemas.game import (
    GameDetailResponse,
    GameListParams,
    GameUpdate,
    PaginatedGamesResponse,
)
from app.schemas.loan import LoanCreate, LoanResponse
from app.services.game_service import GameService
from app.services.loan_service import LoanService

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("", response_model=PaginatedGamesResponse)
def list_games(
    params: GameListParams = Depends(),
    service: GameService = Depends(get_game_service),
):
    return service.list_games(params)


@router.get("/{game_id}", response_model=GameDetailResponse)
def get_game(
    game_id: int,
    service: GameService = Depends(get_game_service),
):
    return service.get_game_detail(game_id)


@router.patch("/{game_id}", response_model=GameDetailResponse)
def update_game(
    game_id: int,
    payload: GameUpdate,
    service: GameService = Depends(get_game_service),
):
    return service.update_game(game_id, payload)


@router.post("/{game_id}/loans", response_model=LoanResponse, status_code=201)
def lend_game(
    game_id: int,
    payload: LoanCreate,
    service: LoanService = Depends(get_loan_service),
):
    return service.lend_game(game_id, payload)
