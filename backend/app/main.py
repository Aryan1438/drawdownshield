from fastapi import FastAPI

app = FastAPI(title="DrawdownShield API")


@app.get("/health")
def health():
    return {"status": "ok"}
