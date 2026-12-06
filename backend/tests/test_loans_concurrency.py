import asyncio
from datetime import date, timedelta

import pytest

from app.models import Game, GameCategory, Loan

pytestmark = pytest.mark.anyio


def add_game(db, *, sku="ASM-9001", copies_owned=1):
    game = Game(
        sku=sku,
        title="Concurrency Test",
        category=GameCategory.family,
        min_players=2,
        max_players=4,
        playtime_minutes=60,
        min_age=8,
        copies_owned=copies_owned,
    )
    db.add(game)
    db.commit()
    db.refresh(game)
    return game


async def test_concurrent_lending_never_exceeds_available_copies(db, client):
    game = add_game(db)

    responses = await asyncio.gather(
        client.post(
            f"/api/games/{game.id}/loans",
            json={"borrower_name": "Ada"},
        ),
        client.post(
            f"/api/games/{game.id}/loans",
            json={"borrower_name": "Lin"},
        ),
    )

    assert sorted(response.status_code for response in responses) == [201, 409]
    db.expire_all()
    assert db.query(Loan).filter(Loan.game_id == game.id).count() == 1

    detail = await client.get(f"/api/games/{game.id}")
    assert detail.status_code == 200
    assert detail.json()["copies_available"] == 0


async def test_returning_a_loan_twice_preserves_return_date(db, client):
    game = add_game(db)
    loan = Loan(
        game_id=game.id,
        borrower_name="Ada",
        borrowed_at=date.today() - timedelta(days=1),
        due_at=date.today() + timedelta(days=13),
        returned_at=None,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)

    first_response = await client.post(f"/api/loans/{loan.id}/return")
    assert first_response.status_code == 200
    returned_at = first_response.json()["returned_at"]

    second_response = await client.post(f"/api/loans/{loan.id}/return")
    assert second_response.status_code == 409

    db.expire_all()
    persisted_loan = db.query(Loan).filter(Loan.id == loan.id).one()
    assert persisted_loan.returned_at.isoformat() == returned_at


async def test_lending_defaults_due_date_to_fourteen_days(db, client):
    game = add_game(db)

    response = await client.post(
        f"/api/games/{game.id}/loans",
        json={"borrower_name": "Ada"},
    )

    assert response.status_code == 201
    loan = response.json()
    borrowed_at = date.fromisoformat(loan["borrowed_at"])
    due_at = date.fromisoformat(loan["due_at"])
    assert due_at == borrowed_at + timedelta(days=14)


@pytest.mark.parametrize(
    "days_from_today",
    [-1, 61],
    ids=["past-date", "more-than-sixty-days-ahead"],
)
async def test_lending_rejects_due_dates_outside_bounds_with_422(
    db, client, days_from_today
):
    game = add_game(db)
    due_at = date.today() + timedelta(days=days_from_today)

    response = await client.post(
        f"/api/games/{game.id}/loans",
        json={
            "borrower_name": "Ada",
            "due_at": due_at.isoformat(),
        },
    )

    assert response.status_code == 422
    assert response.json()["field"] == "due_at"
