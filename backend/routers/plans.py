import json
from datetime import date
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import MealLog, MealPlan, User
from backend.schemas import MealPlanResponse
from backend.services.calculations import detect_nutrient_gaps

router = APIRouter(prefix="/api", tags=["plans"])


@router.get("/meal-plans", response_model=List[MealPlanResponse])
def get_meal_plans(db: Session = Depends(get_db)) -> List[MealPlanResponse]:
    user = db.execute(select(User).order_by(User.user_id.desc()).limit(1)).scalar_one_or_none()
    plans = db.execute(select(MealPlan).order_by(MealPlan.plan_id)).scalars().all()

    gap_keys = set()
    if user:
        today_str = date.today().isoformat()
        logs = db.execute(
            select(MealLog).where(MealLog.user_id == user.user_id, MealLog.log_date == today_str)
        ).scalars().all()
        totals = {
            "protein_g": sum(r.protein_g for r in logs),
            "iron_mg": sum(r.iron_mg for r in logs),
            "calcium_mg": sum(r.calcium_mg for r in logs),
            "fibre_g": sum(r.fibre_g for r in logs),
        }
        gap_keys = {g["nutrient_key"] for g in detect_nutrient_gaps(totals, user.sex)}

    result = []
    for p in plans:
        focus = {x.strip() for x in p.focus_nutrients.split(",") if x.strip()}
        result.append(MealPlanResponse(
            plan_id=p.plan_id,
            title=p.title,
            goal=p.goal,
            calorie_range=p.calorie_range,
            cost_tier=p.cost_tier,
            approx_daily_inr=p.approx_daily_inr,
            focus_nutrients=p.focus_nutrients,
            meals=json.loads(p.meals_json),
            gap_match_count=len(focus & gap_keys),
        ))

    result.sort(key=lambda x: (-x.gap_match_count, x.approx_daily_inr))
    return result
