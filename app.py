from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import ROOT_DIR
from backend.db import Base, SessionLocal, engine
from backend.routers import health, meals, plans, profile, progress
from backend.services.seed import seed_reference_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Healthy Nutrition App API", version="0.2.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")

app.include_router(health.router)
app.include_router(profile.router)
app.include_router(meals.router)
app.include_router(plans.router)
app.include_router(progress.router)


@app.get("/")
def serve_home() -> FileResponse:
    return FileResponse(str(ROOT_DIR / "static" / "index.html"))
