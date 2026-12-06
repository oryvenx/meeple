from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.exceptions import DomainError, domain_error_handler
from app.routers import games, loans

app = FastAPI(title="Meeple API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(DomainError, domain_error_handler)

app.include_router(games.router)
app.include_router(loans.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
