from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import SessionLocal
from app.models import Game, GameCategory, Loan


class SeedGame(BaseModel):
    """Validated game record loaded from seed data"""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    sku: str = Field(pattern=r"^ASM-\d{4}$")
    title: str = Field(min_length=1, max_length=120)
    category: GameCategory
    min_players: int = Field(ge=1, le=20)
    max_players: int = Field(ge=1, le=20)
    playtime_minutes: int = Field(ge=5, le=600)
    min_age: int = Field(ge=3, le=18)
    copies_owned: int = Field(ge=0)

    @model_validator(mode="after")
    def check_player_range(self):
        if self.max_players < self.min_players:
            raise ValueError("max_players must be >= min_players")
        return self


class SeedLoan(BaseModel):
    """Validated loan record loaded from seed data"""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    sku: str
    borrower: str = Field(min_length=1, max_length=80)
    borrowed: date
    due: date
    returned: Optional[date] = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.due <= self.borrowed:
            raise ValueError("due date must be after borrowed date")
        if self.returned and self.returned < self.borrowed:
            raise ValueError("returned date cannot be before borrowed date")
        return self


def parse_file(filepath):
    """Load data"""
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.read().splitlines() + [""]

    records, block, start_line = [], {}, None
    for line_num, line in enumerate(lines, start=1):
        line = line.strip()
        if not line:
            if block:
                records.append((start_line, block))
                block, start_line = {}, None
        elif ":" in line and not line.startswith("#"):
            start_line = start_line or line_num
            key, value = line.split(":", 1)
            block[key.strip().lower()] = value.strip()
    return records


# I used this small dict comprehension to exclude all the missing
# inside clean_game and clean_loan
def pick(data, keys):
    return {key: data[key] for key in keys if key in data}


def clean_game_data(data):
    """Transform game data"""
    d = pick(data, ["sku", "title", "category", "min_age"])

    if "sku" in d:
        d["sku"] = d["sku"].upper()
    if "category" in d:
        d["category"] = d["category"].lower()

    if "players" in data:
        parts = [part.strip() for part in data["players"].split("-")]
        if len(parts) > 2:
            raise ValueError("players must be N or N-M")
        d["min_players"] = parts[0]
        d["max_players"] = parts[-1]

    if "playtime" in data:
        d["playtime_minutes"] = data["playtime"].lower().removesuffix("min").strip()

    if "copies" in data:
        d["copies_owned"] = data["copies"]
    return d


def clean_loan_data(data):
    """Tranform loan data"""
    d = pick(data, ["sku", "borrower", "borrowed", "due"])

    if "sku" in d:
        d["sku"] = d["sku"].upper()

    if "returned" in data and data["returned"].lower() not in ("", "none"):
        d["returned"] = data["returned"]
    return d


def import_game(db, data, seen_skus):
    """Validate then insert game"""
    clean = clean_game_data(data)

    sku = clean.get("sku")
    if sku is not None:
        if sku in seen_skus:
            raise ValueError(f"Duplicate SKU '{sku}' in file")
        seen_skus.add(sku)

    game = SeedGame.model_validate(clean)

    # Running the import twice must not create duplicates
    if db.query(Game).filter(Game.sku == game.sku).first():
        return

    db.add(Game(**game.model_dump()))
    db.commit()


def import_loan(db, data):
    """Validate then insert loan"""
    loan = SeedLoan.model_validate(clean_loan_data(data))

    game = db.query(Game).filter(Game.sku == loan.sku).first()
    if not game:
        raise ValueError(f"Unknown or rejected game SKU '{loan.sku}'")

    # Running the import twice must not create duplicates
    already_exists = (
        db.query(Loan)
        .filter_by(
            game_id=game.id,
            borrower_name=loan.borrower,
            borrowed_at=loan.borrowed,
            due_at=loan.due,
            returned_at=loan.returned,
        )
        .first()
    )
    if already_exists:
        return

    # Active loans cannot go above the number of copies owned
    if loan.returned is None:
        active = (
            db.query(Loan)
            .filter(Loan.game_id == game.id, Loan.returned_at.is_(None))
            .count()
        )
        if active >= game.copies_owned:
            raise ValueError(f"No available copies for '{loan.sku}'")

    db.add(
        Loan(
            game_id=game.id,
            borrower_name=loan.borrower,
            borrowed_at=loan.borrowed,
            due_at=loan.due,
            returned_at=loan.returned,
        )
    )
    db.commit()


def format_error(exc):
    """Errors formatter"""
    if isinstance(exc, ValidationError):
        first = exc.errors()[0]
        field_name = ".".join(str(x) for x in first["loc"])
        message = first["msg"].removeprefix("Value error, ")
        return f"{field_name}: {message}" if field_name else message
    return str(exc)


def run_import(filepath):
    """Import seed data"""
    counts = {
        "game": {"accepted": 0, "rejected": 0},
        "loan": {"accepted": 0, "rejected": 0},
    }
    errors = []
    seen_skus = set()
    db = SessionLocal()

    try:
        for line, data in parse_file(filepath):
            record_type = data.get("record", "").lower()
            if record_type not in counts:
                errors.append(f"Line {line}: Unknown record type '{record_type}'")
                continue

            try:
                if record_type == "game":
                    import_game(db, data, seen_skus)
                else:
                    import_loan(db, data)
                counts[record_type]["accepted"] += 1
            except (ValueError, SQLAlchemyError) as e:
                db.rollback()
                counts[record_type]["rejected"] += 1
                errors.append(f"Line {line} ({record_type}): {format_error(e)}")
    finally:
        db.close()

    return counts, errors


if __name__ == "__main__":
    path = "/seed/library.txt"
    import_counts, import_errors = run_import(path)

    print(
        f"Games: {import_counts['game']['accepted']} accepted, "
        f"{import_counts['game']['rejected']} rejected"
    )
    print(
        f"Loans: {import_counts['loan']['accepted']} accepted, "
        f"{import_counts['loan']['rejected']} rejected"
    )
    for error_message in import_errors:
        print(f"  - {error_message}")
