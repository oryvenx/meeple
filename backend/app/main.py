from fastapi import FastAPI

app = FastAPI(title="Meeple")


@app.get("/health")
def health_check():
    return {"status": "ok"}
