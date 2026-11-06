from fastapi import FastAPI

app = FastAPI(title="ATLAS")

@app.get("/health")
async def health():
    return {"status": "ok"}