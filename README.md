# Meeple

## Setup

1. Copy the env.example
```bash
cp .env.example .env
```

2. Start the stack
```bash
docker compose up -d --build
```

3. Seed the data
```bash
docker compose exec backend uv run python -m app.scripts.pipeline
```

4. Run the test
```bash
docker compose exec backend uv run pytest -v
```

5. The front end is dicoverable at: http://localhost:5173/

## Tool choices
- Below are my external tool choices that I used in the project
### Backend
- Pydantic was used to defines and validates API schemas
- SQLAlchemy ORM was used to maps Python models to database tables and manages database
  sessions. It also provide check_constraint function so it help simplify the code
- uv installs and locks Python dependencies using `pyproject.toml` and
  `uv.lock`.


### Linting and precommit hook
- I used black and pylint for linting
- They were called inside the pre-commit hook to autofix common errors like trailling whitespaces,
limit the length of the line and naming convention

### Testing and code quality
- Other than pytest, I also added a postman collection inside /backend if you want to test the routes

## What Is Missing (Time Constraint)

- Part 6 (CR-1: Members): Not implemented within the 3-hour time limit.
- Planned implementation: Introduce a `members` table with `name` and a unique `normalized_name`,
add a nullable `member_id` FK on `loans`, backfill `members` so the earliest loan's spelling is
kept, link existing loans, e, and drop `borrower_name` with a reversible `downgrade()`
that restores `borrower_name` from `members` before dropping the table.

- Also for the models, I would have used Pydantic for validation as well but it would have been
more complex and I did not have enough time to do so

## AI tool usage
- Vscode copilot: generate test cases as I believe AI is very useful for doing such thing
- Claude : generated both models with proper prompt make it use the ORM
- Claude: generated the css for catalog and game detail view

## Two people click Borrow on the last copy of a game at the same moment. What does your implementation do, and how would you guarantee correctness?
- In the current implementation, both requests read active_count inside separate transactions
before either commits so both see 1 available copy and both insert a loan. To guarantee
correctness in PostgreSQL, I would lock the parent games row at the start of the transaction

## How does your frontend know the API URL, and what changes when it is built into static files served by a web server?
- The frontend reads import.meta.env.VITE_API_URLin src/api.js. When built into static files changing
the container's VITE_API_URL env won't affect the compiled JS bundle.
