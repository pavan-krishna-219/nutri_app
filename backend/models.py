from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.db import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(16), nullable=False)
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    activity_level: Mapped[str] = mapped_column(String(32), nullable=False)
    goal: Mapped[str] = mapped_column(String(16), nullable=False)
    bmi: Mapped[float] = mapped_column(Float, nullable=False)
    bmi_category: Mapped[str] = mapped_column(String(32), nullable=False)
    bmr: Mapped[float] = mapped_column(Float, nullable=False)
    tdee: Mapped[float] = mapped_column(Float, nullable=False)
    calorie_target: Mapped[float] = mapped_column(Float, nullable=False)
    water_glasses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class Food(Base):
    __tablename__ = "foods"

    food_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    local_name: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    energy_kcal: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Float, nullable=False)
    fat_g: Mapped[float] = mapped_column(Float, nullable=False)
    iron_mg: Mapped[float] = mapped_column(Float, nullable=False)
    calcium_mg: Mapped[float] = mapped_column(Float, nullable=False)
    fibre_g: Mapped[float] = mapped_column(Float, nullable=False)
    cost_tier: Mapped[str] = mapped_column(String(24), nullable=False)
    approx_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    ifct_code: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)


class MealLog(Base):
    __tablename__ = "meal_logs"
    __table_args__ = (Index("ix_meal_logs_user_date", "user_id", "log_date"),)

    log_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    food_id: Mapped[int] = mapped_column(Integer, ForeignKey("foods.food_id"), nullable=False)
    log_date: Mapped[str] = mapped_column(String(16), nullable=False)
    meal_type: Mapped[str] = mapped_column(String(24), nullable=False)
    quantity_g: Mapped[float] = mapped_column(Float, nullable=False)
    energy_kcal: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Float, nullable=False)
    fat_g: Mapped[float] = mapped_column(Float, nullable=False)
    iron_mg: Mapped[float] = mapped_column(Float, nullable=False)
    calcium_mg: Mapped[float] = mapped_column(Float, nullable=False)
    fibre_g: Mapped[float] = mapped_column(Float, nullable=False)


class MealPlan(Base):
    __tablename__ = "meal_plans"

    plan_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    goal: Mapped[str] = mapped_column(String(24), nullable=False)
    calorie_range: Mapped[str] = mapped_column(String(40), nullable=False)
    cost_tier: Mapped[str] = mapped_column(String(24), nullable=False)
    approx_daily_inr: Mapped[float] = mapped_column(Float, nullable=False)
    focus_nutrients: Mapped[str] = mapped_column(String(120), nullable=False)
    meals_json: Mapped[str] = mapped_column(Text, nullable=False)


class Reminder(Base):
    __tablename__ = "reminders"

    reminder_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    reminder_type: Mapped[str] = mapped_column(String(24), nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(16), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    enabled: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class ProgressEntry(Base):
    __tablename__ = "progress_entries"
    __table_args__ = (Index("ix_progress_user_date", "user_id", "entry_date"),)

    entry_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    entry_date: Mapped[str] = mapped_column(String(16), nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    calories_kcal: Mapped[float] = mapped_column(Float, nullable=False)
    water_glasses: Mapped[int] = mapped_column(Integer, nullable=False)


class Tip(Base):
    __tablename__ = "tips"

    tip_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nutrient: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    local_sources: Mapped[str] = mapped_column(Text, nullable=False)
    awareness_tip: Mapped[str] = mapped_column(Text, nullable=False)
