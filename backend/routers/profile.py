from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import ProgressEntry, Reminder, User
from backend.schemas import ProfileResponse, ProfileUpsert, ReminderToggleRequest, WaterDeltaRequest
from backend.services.calculations import calculate_bmi, calculate_calorie_target

router = APIRouter(prefix="/api", tags=["profile"])


def _build_profile_response(db: Session) -> ProfileResponse:
    user = db.execute(select(User).order_by(User.user_id.desc()).limit(1)).scalar_one_or_none()
    if not user:
        return ProfileResponse(user=None, reminders=[])
    reminders = db.execute(
        select(Reminder).where(Reminder.user_id == user.user_id).order_by(Reminder.reminder_id)
    ).scalars().all()
    return ProfileResponse(user=user, reminders=list(reminders))


@router.get("/profile", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db)) -> ProfileResponse:
    return _build_profile_response(db)


@router.post("/profile", response_model=ProfileResponse)
def save_profile(payload: ProfileUpsert, db: Session = Depends(get_db)) -> ProfileResponse:
    bmi, bmi_cat = calculate_bmi(payload.weight_kg, payload.height_cm)
    cal = calculate_calorie_target(
        payload.weight_kg, payload.height_cm, payload.age, payload.sex, payload.activity_level, payload.goal
    )

    existing = db.execute(select(User).order_by(User.user_id.desc()).limit(1)).scalar_one_or_none()
    if existing:
        existing.name = payload.name
        existing.age = payload.age
        existing.sex = payload.sex
        existing.height_cm = payload.height_cm
        existing.weight_kg = payload.weight_kg
        existing.activity_level = payload.activity_level
        existing.goal = payload.goal
        existing.bmi = bmi
        existing.bmi_category = bmi_cat
        existing.bmr = cal["bmr"]
        existing.tdee = cal["tdee"]
        existing.calorie_target = cal["calorie_target"]
    else:
        user = User(
            name=payload.name,
            age=payload.age,
            sex=payload.sex,
            height_cm=payload.height_cm,
            weight_kg=payload.weight_kg,
            activity_level=payload.activity_level,
            goal=payload.goal,
            bmi=bmi,
            bmi_category=bmi_cat,
            bmr=cal["bmr"],
            tdee=cal["tdee"],
            calorie_target=cal["calorie_target"],
            water_glasses=0,
        )
        db.add(user)
        db.flush()
        db.add_all([
            Reminder(user_id=user.user_id, reminder_type="water", scheduled_time="09:00", label="Hydration check", enabled=1),
            Reminder(user_id=user.user_id, reminder_type="sleep", scheduled_time="22:30", label="Wind-down & 7-8h sleep", enabled=1),
            Reminder(user_id=user.user_id, reminder_type="activity", scheduled_time="17:30", label="20-min brisk walk / stretch", enabled=1),
        ])

    db.commit()
    return _build_profile_response(db)


@router.post("/water")
def update_water(payload: WaterDeltaRequest, db: Session = Depends(get_db)) -> dict:
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.water_glasses = max(0, min(16, int(user.water_glasses) + payload.delta))

    today_str = date.today().isoformat()
    entry = db.execute(
        select(ProgressEntry).where(ProgressEntry.user_id == user.user_id, ProgressEntry.entry_date == today_str)
    ).scalar_one_or_none()
    if entry:
        entry.water_glasses = user.water_glasses

    db.commit()
    return {"user_id": user.user_id, "water_glasses": user.water_glasses}


@router.patch("/reminders/{reminder_id}")
def toggle_reminder(reminder_id: int, payload: ReminderToggleRequest, db: Session = Depends(get_db)) -> dict:
    reminder = db.get(Reminder, reminder_id)
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    reminder.enabled = 1 if payload.enabled else 0
    db.commit()
    return {"reminder_id": reminder_id, "enabled": payload.enabled}
