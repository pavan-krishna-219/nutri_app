from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import ProgressEntry, Tip, User
from backend.services.calculations import summarize_weekly_progress
from backend.services.seed import seed_demo_workspace

router = APIRouter(prefix="/api", tags=["progress"])


@router.get("/progress")
def get_progress(db: Session = Depends(get_db)) -> dict:
    user = db.execute(select(User).order_by(User.user_id.desc()).limit(1)).scalar_one_or_none()
    if not user:
        return {"entries": [], "summary": summarize_weekly_progress([])}
    rows = db.execute(
        select(ProgressEntry)
        .where(ProgressEntry.user_id == user.user_id)
        .order_by(ProgressEntry.entry_date.asc())
        .limit(14)
    ).scalars().all()
    entries = [
        {
            "entry_id": r.entry_id,
            "entry_date": r.entry_date,
            "weight_kg": r.weight_kg,
            "calories_kcal": r.calories_kcal,
            "water_glasses": r.water_glasses,
        }
        for r in rows
    ]
    return {"entries": entries, "summary": summarize_weekly_progress(entries)}


@router.get("/tips")
def list_tips(db: Session = Depends(get_db)) -> List[dict]:
    rows = db.execute(select(Tip).order_by(Tip.tip_id)).scalars().all()
    return [
        {
            "tip_id": t.tip_id,
            "nutrient": t.nutrient,
            "why_it_matters": t.why_it_matters,
            "local_sources": t.local_sources,
            "awareness_tip": t.awareness_tip,
        }
        for t in rows
    ]


@router.post("/demo-seed")
def demo_seed(db: Session = Depends(get_db)) -> dict:
    user_id = seed_demo_workspace(db)
    return {"status": "demo_seeded", "user_id": user_id}
