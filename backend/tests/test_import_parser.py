from pathlib import Path

import pytest

from app.models import Game, Loan
from app.scripts.pipeline import parse_file, run_import

pytestmark = pytest.mark.anyio


def write_records(tmp_path, *records):
    path = tmp_path / "library.txt"
    path.write_text("\n\n".join(records) + "\n", encoding="utf-8")
    return path


def game_record(sku="ASM-0001", overrides=None, extra=()):
    values = {
        "title": "Test Game",
        "category": "family",
        "players": "2-4",
        "playtime": "60",
        "min_age": "8",
        "copies": "1",
    }
    values.update(overrides or {})
    lines = ["record: game", f"sku: {sku}"]
    lines.extend(
        f"{key}: {value}" for key, value in values.items() if value is not None
    )
    lines.extend(extra)
    return "\n".join(lines)


def loan_record(
    sku,
    *,
    borrower="Test Borrower",
    borrowed="2025-01-01",
    due="2025-01-15",
    returned="none",
):
    return "\n".join(
        [
            "record: loan",
            f"sku: {sku}",
            f"borrower: {borrower}",
            f"borrowed: {borrowed}",
            f"due: {due}",
            f"returned: {returned}",
        ]
    )


async def test_valid_game_record_parses_expected_fields(tmp_path):
    path = write_records(
        tmp_path,
        game_record(
            "ASM-0001",
            {
                "title": "Catan",
                "category": "strategy",
                "players": "3-4",
                "playtime": "90",
                "min_age": "10",
                "copies": "2",
            },
        ),
    )

    assert parse_file(str(path)) == [
        (
            1,
            {
                "record": "game",
                "sku": "ASM-0001",
                "title": "Catan",
                "category": "strategy",
                "players": "3-4",
                "playtime": "90",
                "min_age": "10",
                "copies": "2",
            },
        )
    ]


async def test_player_ranges_parse_as_minimum_and_maximum(db, tmp_path):
    path = write_records(
        tmp_path,
        game_record("ASM-0001", {"players": "3-4"}),
        game_record("ASM-0002", {"players": "2"}),
    )
    counts, errors = run_import(str(path))

    assert counts["game"] == {"accepted": 2, "rejected": 0}
    assert not errors
    games = {game.sku: game for game in db.query(Game).all()}
    assert (games["ASM-0001"].min_players, games["ASM-0001"].max_players) == (3, 4)
    assert (games["ASM-0002"].min_players, games["ASM-0002"].max_players) == (2, 2)


async def test_playtime_units_parse_to_minutes(db, tmp_path):
    path = write_records(
        tmp_path,
        game_record("ASM-0001", {"playtime": "60 min"}),
        game_record("ASM-0002", {"playtime": "60"}),
    )
    counts, errors = run_import(str(path))

    assert counts["game"] == {"accepted": 2, "rejected": 0}
    assert not errors
    assert {game.playtime_minutes for game in db.query(Game).all()} == {60}


async def test_sku_key_is_case_insensitive_and_value_is_uppercased(db, tmp_path):
    path = write_records(
        tmp_path,
        "\n".join(
            [
                "record: game",
                "SKU: asm-0008",
                "title: Jaipur",
                "category: card",
                "players: 2",
                "playtime: 30",
                "min_age: 10",
                "copies: 1",
            ]
        ),
    )
    counts, errors = run_import(str(path))

    assert counts["game"] == {"accepted": 1, "rejected": 0}
    assert not errors
    assert db.query(Game).one().sku == "ASM-0008"


async def test_returned_none_imports_as_null(db, tmp_path):
    path = write_records(
        tmp_path,
        game_record("ASM-0001"),
        loan_record("ASM-0001", returned="none"),
    )
    counts, errors = run_import(str(path))

    assert counts == {
        "game": {"accepted": 1, "rejected": 0},
        "loan": {"accepted": 1, "rejected": 0},
    }
    assert not errors
    assert db.query(Loan).one().returned_at is None


async def test_unknown_game_keys_are_accepted(db, tmp_path):
    path = write_records(
        tmp_path,
        game_record("ASM-0001", extra=("notes: extra data",)),
    )
    counts, errors = run_import(str(path))

    assert counts["game"] == {"accepted": 1, "rejected": 0}
    assert not errors
    assert db.query(Game).one().sku == "ASM-0001"


@pytest.mark.parametrize(
    ("contents", "start_line", "reason"),
    [
        pytest.param(
            "record: spaceship\n",
            1,
            "Unknown record type 'spaceship'",
            id="unknown-record-type",
        ),
        pytest.param(
            game_record("ASM-0001", {"title": None}),
            1,
            "title: Field required",
            id="missing-required-field",
        ),
        pytest.param(
            "\n\n".join((game_record("ASM-0002"), game_record("ASM-0002"))) + "\n",
            10,
            "Duplicate SKU 'ASM-0002' in file",
            id="duplicate-sku",
        ),
        pytest.param(
            loan_record("ASM-0099"),
            1,
            "Unknown or rejected game SKU 'ASM-0099'",
            id="unknown-game-sku",
        ),
        pytest.param(
            "\n\n".join(
                (
                    game_record("ASM-0006", {"copies": "1"}),
                    loan_record("ASM-0006", borrower="Ada"),
                    loan_record("ASM-0006", borrower="Lin"),
                )
            )
            + "\n",
            17,
            "No available copies for 'ASM-0006'",
            id="loan-exceeds-copies-owned",
        ),
        pytest.param(
            loan_record(
                "ASM-0003",
                borrowed="2025-01-02",
                due="2025-01-01",
            ),
            1,
            "due date must be after borrowed date",
            id="due-before-borrowed",
        ),
        pytest.param(
            game_record("ASM-0010", {"category": "tile-laying"}),
            1,
            "category: Input should be",
            id="invalid-category",
        ),
        pytest.param(
            game_record("ASM-0011", {"players": "4-2"}),
            1,
            "max_players must be >= min_players",
            id="max-players-below-minimum",
        ),
        pytest.param(
            game_record("ASM-0012", {"copies": "-1"}),
            1,
            "copies_owned: Input should be greater than or equal to 0",
            id="negative-copies-owned",
        ),
        pytest.param(
            game_record("ASM-10011"),
            1,
            "sku: String should match pattern",
            id="invalid-sku-format",
        ),
    ],
)
async def test_rejections_include_start_line_and_reason(
    tmp_path, contents, start_line, reason
):
    path = tmp_path / "library.txt"
    path.write_text(contents, encoding="utf-8")

    _, errors = run_import(str(path))

    assert any(
        error.startswith(f"Line {start_line}") and reason in error for error in errors
    )


async def test_seed_file_has_expected_accepted_and_rejected_counts(seed):
    counts, _ = seed

    assert counts == {
        "game": {"accepted": 9, "rejected": 5},
        "loan": {"accepted": 5, "rejected": 4},
    }


async def test_running_importer_twice_does_not_insert_duplicates(seed, db):
    assert seed[0]["game"]["accepted"] == 9
    games_before = db.query(Game).count()
    loans_before = db.query(Loan).count()

    seed_file = Path(__file__).resolve().parents[2] / "seed" / "library.txt"
    run_import(str(seed_file))
    db.expire_all()

    assert db.query(Game).count() == games_before
    assert db.query(Loan).count() == loans_before
