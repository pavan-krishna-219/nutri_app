from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ProfileUpsert(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    age: int = Field(..., ge=10, le=110)
    sex: str = Field(..., pattern="^(male|female|other)$")
    height_cm: float = Field(..., gt=80, le=250)
    weight_kg: float = Field(..., gt=20, le=300)
    activity_level: str = Field(
        default="lightly_active",
        pattern="^(sedentary|lightly_active|moderately_active|very_active)$",
    )
    goal: str = Field(default="maintain", pattern="^(lose|maintain|gain)$")


class MealLogCreate(BaseModel):
    user_id: int
    food_id: int
    meal_type: str = Field(..., pattern="^(Breakfast|Lunch|Snack|Dinner)$")
    quantity_g: float = Field(..., gt=10, le=1500)
    log_date: Optional[str] = None


class WaterDeltaRequest(BaseModel):
    user_id: int
    delta: int = Field(default=1, ge=-8, le=8)


class ReminderToggleRequest(BaseModel):
    enabled: bool


class ReminderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    reminder_id: int
    user_id: int
    reminder_type: str
    scheduled_time: str
    label: str
    enabled: int


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    name: str
    age: int
    sex: str
    height_cm: float
    weight_kg: float
    activity_level: str
    goal: str
    bmi: float
    bmi_category: str
    bmr: float
    tdee: float
    calorie_target: float
    water_glasses: int


class ProfileResponse(BaseModel):
    user: Optional[UserResponse] = None
    reminders: List[ReminderResponse] = []


class MealPlanResponse(BaseModel):
    plan_id: int
    title: str
    goal: str
    calorie_range: str
    cost_tier: str
    approx_daily_inr: float
    focus_nutrients: str
    meals: List[Dict[str, Any]]
    gap_match_count: int = 0
