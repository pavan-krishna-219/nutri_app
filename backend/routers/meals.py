import csv
import io
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import Food, MealLog, ProgressEntry, User
from backend.schemas import MealLogCreate
from backend.services.calculations import detect_nutrient_gaps, scale_nutrients

router = APIRouter(prefix="/api", tags=["meals"])


def _sync_progress_calories(db: Session, user: User, log_date: str) -> float:
    total_kcal = float(
        db.execute(
            select(func.coalesce(func.sum(MealLog.energy_kcal), 0.0)).where(
                MealLog.user_id == user.user_id, MealLog.log_date == log_date
            )
        ).scalar_one()
    )
    entry = db.execute(
        select(ProgressEntry).where(ProgressEntry.user_id == user.user_id, ProgressEntry.entry_date == log_date)
    ).scalar_one_or_none()
    if entry:
        entry.calories_kcal = round(total_kcal, 1)
    else:
        db.add(ProgressEntry(
            user_id=user.user_id,
            entry_date=log_date,
            weight_kg=user.weight_kg,
            calories_kcal=round(total_kcal, 1),
            water_glasses=user.water_glasses,
        ))
    return round(total_kcal, 1)


@router.get("/foods")
def list_foods(q: str = Query(default=""), db: Session = Depends(get_db)) -> List[dict]:
    stmt = select(Food)
    if q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Food.name.ilike(pattern), Food.local_name.ilike(pattern), Food.category.ilike(pattern))
        )
    rows = db.execute(stmt.order_by(Food.category, Food.name)).scalars().all()
    return [
        {
            "food_id": f.food_id,
            "name": f.name,
            "local_name": f.local_name,
            "category": f.category,
            "energy_kcal": f.energy_kcal,
            "protein_g": f.protein_g,
            "carbs_g": f.carbs_g,
            "fat_g": f.fat_g,
            "iron_mg": f.iron_mg,
            "calcium_mg": f.calcium_mg,
            "fibre_g": f.fibre_g,
            "cost_tier": f.cost_tier,
            "approx_price_inr": f.approx_price_inr,
            "ifct_code": f.ifct_code,
        }
        for f in rows
    ]


@router.post("/meals")
def add_meal_log(payload: MealLogCreate, db: Session = Depends(get_db)) -> dict:
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Create a profile first.")
    food = db.get(Food, payload.food_id)
    if not food:
        raise HTTPException(status_code=404, detail="Food not found.")

    scaled = scale_nutrients(
        {
            "energy_kcal": food.energy_kcal,
            "protein_g": food.protein_g,
            "carbs_g": food.carbs_g,
            "fat_g": food.fat_g,
            "iron_mg": food.iron_mg,
            "calcium_mg": food.calcium_mg,
            "fibre_g": food.fibre_g,
        },
        payload.quantity_g,
    )
    log_date = payload.log_date or date.today().isoformat()

    log = MealLog(
        user_id=user.user_id,
        food_id=food.food_id,
        log_date=log_date,
        meal_type=payload.meal_type,
        quantity_g=payload.quantity_g,
        **scaled,
    )
    db.add(log)
    db.flush()
    day_kcal = _sync_progress_calories(db, user, log_date)
    db.commit()
    return {"status": "logged", "log_id": log.log_id, "log_date": log_date, "day_kcal": day_kcal, "scaled_nutrients": scaled}


@router.delete("/meals/{log_id}")
def delete_meal_log(log_id: int, db: Session = Depends(get_db)) -> dict:
    log = db.get(MealLog, log_id)
    if not log:
        raise HTTPException(status_code=404, detail="Meal log not found")
    user = db.get(User, log.user_id)
    log_date = log.log_date
    db.delete(log)
    db.flush()
    if user:
        _sync_progress_calories(db, user, log_date)
    db.commit()
    return {"status": "deleted", "log_id": log_id}


@router.get("/dashboard")
def get_dashboard(log_date: Optional[str] = None, db: Session = Depends(get_db)) -> dict:
    user = db.execute(select(User).order_by(User.user_id.desc()).limit(1)).scalar_one_or_none()
    if not user:
        return {"profile_exists": False}

    target_date = log_date or date.today().isoformat()
    rows = db.execute(
        select(MealLog, Food)
        .join(Food, MealLog.food_id == Food.food_id)
        .where(MealLog.user_id == user.user_id, MealLog.log_date == target_date)
        .order_by(MealLog.log_id.desc())
    ).all()

    logs = [
        {
            "log_id": ml.log_id,
            "user_id": ml.user_id,
            "food_id": ml.food_id,
            "food_name": f.name,
            "local_name": f.local_name,
            "cost_tier": f.cost_tier,
            "log_date": ml.log_date,
            "meal_type": ml.meal_type,
            "quantity_g": ml.quantity_g,
            "energy_kcal": ml.energy_kcal,
            "protein_g": ml.protein_g,
            "carbs_g": ml.carbs_g,
            "fat_g": ml.fat_g,
            "iron_mg": ml.iron_mg,
            "calcium_mg": ml.calcium_mg,
            "fibre_g": ml.fibre_g,
        }
        for ml, f in rows
    ]

    totals = {
        "energy_kcal": round(sum(r["energy_kcal"] for r in logs), 1),
        "protein_g": round(sum(r["protein_g"] for r in logs), 1),
        "carbs_g": round(sum(r["carbs_g"] for r in logs), 1),
        "fat_g": round(sum(r["fat_g"] for r in logs), 1),
        "iron_mg": round(sum(r["iron_mg"] for r in logs), 1),
        "calcium_mg": round(sum(r["calcium_mg"] for r in logs), 1),
        "fibre_g": round(sum(r["fibre_g"] for r in logs), 1),
    }
    gaps = detect_nutrient_gaps(totals, user.sex)

    return {
        "profile_exists": True,
        "date": target_date,
        "user": {
            "user_id": user.user_id,
            "name": user.name,
            "age": user.age,
            "sex": user.sex,
            "height_cm": user.height_cm,
            "weight_kg": user.weight_kg,
            "activity_level": user.activity_level,
            "goal": user.goal,
            "bmi": user.bmi,
            "bmi_category": user.bmi_category,
            "bmr": user.bmr,
            "tdee": user.tdee,
            "calorie_target": user.calorie_target,
            "water_glasses": user.water_glasses,
        },
        "totals": totals,
        "gaps": gaps,
        "logs": logs,
    }


@router.get("/export/meals.csv")
def export_meals_csv(db: Session = Depends(get_db)) -> StreamingResponse:
    rows = db.execute(
        select(MealLog, Food.name)
        .join(Food, MealLog.food_id == Food.food_id)
        .order_by(MealLog.log_date.desc(), MealLog.log_id.desc())
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["log_id", "date", "meal_type", "food", "quantity_g", "kcal", "protein_g", "iron_mg", "calcium_mg", "fibre_g"])
    for ml, food_name in rows:
        writer.writerow([
            ml.log_id, ml.log_date, ml.meal_type, food_name, ml.quantity_g,
            ml.energy_kcal, ml.protein_g, ml.iron_mg, ml.calcium_mg, ml.fibre_g,
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="meal_logs.csv"'},
    )
