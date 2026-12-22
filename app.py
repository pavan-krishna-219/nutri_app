import json
from datetime import date, timedelta
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from calculations import (
    calculate_bmi,
    calculate_calorie_target,
    detect_nutrient_gaps,
    scale_nutrients,
)
from database import fetch_all, fetch_one, get_connection, init_db
from seed_data import seed_reference_data

app = FastAPI(title="Healthy Nutrition App API", version="0.1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")


class ProfileInput(BaseModel):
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


class MealLogInput(BaseModel):
    user_id: int
    food_id: int
    meal_type: str = Field(..., pattern="^(Breakfast|Lunch|Snack|Dinner)$")
    quantity_g: float = Field(..., gt=10, le=1500)
    log_date: Optional[str] = None


class WaterInput(BaseModel):
    user_id: int
    delta: int = Field(default=1, ge=-8, le=8)


class ReminderToggleInput(BaseModel):
    enabled: bool


@app.on_event("startup")
def startup_event() -> None:
    init_db()
    conn = get_connection()
    seed_reference_data(conn)
    conn.close()


@app.get("/")
def serve_home() -> FileResponse:
    return FileResponse("static/index.html")


@app.get("/api/foods")
def list_foods(q: str = Query(default="")) -> List[dict]:
    if q.strip():
        like = f"%{q.strip()}%"
        return fetch_all(
            "SELECT * FROM foods WHERE name LIKE ? OR local_name LIKE ? OR category LIKE ? ORDER BY name",
            (like, like, like),
        )
    return fetch_all("SELECT * FROM foods ORDER BY category, name")


@app.get("/api/tips")
def list_tips() -> List[dict]:
    return fetch_all("SELECT * FROM tips ORDER BY tip_id")


@app.get("/api/profile")
def get_latest_profile() -> dict:
    user = fetch_one("SELECT * FROM users ORDER BY user_id DESC LIMIT 1")
    if not user:
        return {"user": None}
    reminders = fetch_all("SELECT * FROM reminders WHERE user_id = ? ORDER BY reminder_id", (user["user_id"],))
    return {"user": user, "reminders": reminders}


@app.post("/api/profile")
def save_profile(payload: ProfileInput) -> dict:
    bmi, bmi_cat = calculate_bmi(payload.weight_kg, payload.height_cm)
    cal = calculate_calorie_target(
        weight_kg=payload.weight_kg,
        height_cm=payload.height_cm,
        age=payload.age,
        sex=payload.sex,
        activity_level=payload.activity_level,
        goal=payload.goal,
    )

    conn = get_connection()
    cur = conn.cursor()
    existing = cur.execute("SELECT user_id, water_glasses FROM users ORDER BY user_id DESC LIMIT 1").fetchone()

    if existing:
        user_id = existing["user_id"]
        cur.execute(
            """
            UPDATE users
            SET name=?, age=?, sex=?, height_cm=?, weight_kg=?, activity_level=?, goal=?,
                bmi=?, bmi_category=?, bmr=?, tdee=?, calorie_target=?, updated_at=datetime('now')
            WHERE user_id=?
            """,
            (
                payload.name, payload.age, payload.sex, payload.height_cm, payload.weight_kg,
                payload.activity_level, payload.goal, bmi, bmi_cat, cal["bmr"], cal["tdee"],
                cal["calorie_target"], user_id,
            ),
        )
    else:
        cur.execute(
            """
            INSERT INTO users
            (name, age, sex, height_cm, weight_kg, activity_level, goal, bmi, bmi_category, bmr, tdee, calorie_target, water_glasses)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                payload.name, payload.age, payload.sex, payload.height_cm, payload.weight_kg,
                payload.activity_level, payload.goal, bmi, bmi_cat, cal["bmr"], cal["tdee"],
                cal["calorie_target"],
            ),
        )
        user_id = cur.lastrowid

        default_reminders = [
            (user_id, "water", "09:00", "Hydration check (glass of water)", 1),
            (user_id, "sleep", "22:30", "Wind-down & 7-8h sleep reminder", 1),
            (user_id, "activity", "17:30", "20-min brisk walk / stretch", 1),
        ]
        cur.executemany(
            "INSERT INTO reminders (user_id, reminder_type, scheduled_time, label, enabled) VALUES (?, ?, ?, ?, ?)",
            default_reminders,
        )

    conn.commit()
    conn.close()
    return get_latest_profile()


@app.post("/api/water")
def update_water(payload: WaterInput) -> dict:
    user = fetch_one("SELECT * FROM users WHERE user_id = ?", (payload.user_id,))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    new_glasses = max(0, min(16, int(user["water_glasses"]) + payload.delta))
    conn = get_connection()
    conn.execute("UPDATE users SET water_glasses = ? WHERE user_id = ?", (new_glasses, payload.user_id))
    today = date.today().isoformat()
    entry = fetch_one("SELECT entry_id FROM progress_entries WHERE user_id = ? AND entry_date = ?", (payload.user_id, today))
    if entry:
        conn.execute("UPDATE progress_entries SET water_glasses = ? WHERE entry_id = ?", (new_glasses, entry["entry_id"]))
    conn.commit()
    conn.close()
    return {"user_id": payload.user_id, "water_glasses": new_glasses}


@app.post("/api/meals")
def add_meal_log(payload: MealLogInput) -> dict:
    user = fetch_one("SELECT * FROM users WHERE user_id = ?", (payload.user_id,))
    if not user:
        raise HTTPException(status_code=404, detail="Create a profile first.")
    food = fetch_one("SELECT * FROM foods WHERE food_id = ?", (payload.food_id,))
    if not food:
        raise HTTPException(status_code=404, detail="Food not found.")

    scaled = scale_nutrients(food, payload.quantity_g)
    log_date = payload.log_date or date.today().isoformat()

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO meal_logs
        (user_id, food_id, log_date, meal_type, quantity_g, energy_kcal, protein_g, carbs_g, fat_g, iron_mg, calcium_mg, fibre_g)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.user_id, payload.food_id, log_date, payload.meal_type, payload.quantity_g,
            scaled["energy_kcal"], scaled["protein_g"], scaled["carbs_g"], scaled["fat_g"],
            scaled["iron_mg"], scaled["calcium_mg"], scaled["fibre_g"],
        ),
    )

    day_kcal = conn.execute(
        "SELECT COALESCE(SUM(energy_kcal), 0) FROM meal_logs WHERE user_id = ? AND log_date = ?",
        (payload.user_id, log_date),
    ).fetchone()[0]
    existing_pe = conn.execute(
        "SELECT entry_id FROM progress_entries WHERE user_id = ? AND entry_date = ?",
        (payload.user_id, log_date),
    ).fetchone()
    if existing_pe:
        conn.execute("UPDATE progress_entries SET calories_kcal = ? WHERE entry_id = ?", (day_kcal, existing_pe["entry_id"]))
    else:
        conn.execute(
            "INSERT INTO progress_entries (user_id, entry_date, weight_kg, calories_kcal, water_glasses) VALUES (?, ?, ?, ?, ?)",
            (payload.user_id, log_date, user["weight_kg"], day_kcal, user["water_glasses"]),
        )

    conn.commit()
    conn.close()
    return {"status": "logged", "log_date": log_date, "scaled_nutrients": scaled}


@app.get("/api/dashboard")
def get_dashboard(log_date: Optional[str] = None) -> dict:
    user = fetch_one("SELECT * FROM users ORDER BY user_id DESC LIMIT 1")
    if not user:
        return {"profile_exists": False}

    target_date = log_date or date.today().isoformat()
    logs = fetch_all(
        """
        SELECT ml.*, f.name AS food_name, f.local_name, f.cost_tier
        FROM meal_logs ml
        JOIN foods f ON ml.food_id = f.food_id
        WHERE ml.user_id = ? AND ml.log_date = ?
        ORDER BY ml.log_id DESC
        """,
        (user["user_id"], target_date),
    )

    totals = {
        "energy_kcal": round(sum(r["energy_kcal"] for r in logs), 1),
        "protein_g": round(sum(r["protein_g"] for r in logs), 1),
        "carbs_g": round(sum(r["carbs_g"] for r in logs), 1),
        "fat_g": round(sum(r["fat_g"] for r in logs), 1),
        "iron_mg": round(sum(r["iron_mg"] for r in logs), 1),
        "calcium_mg": round(sum(r["calcium_mg"] for r in logs), 1),
        "fibre_g": round(sum(r["fibre_g"] for r in logs), 1),
    }
    gaps = detect_nutrient_gaps(totals, user["sex"])

    return {
        "profile_exists": True,
        "date": target_date,
        "user": user,
        "totals": totals,
        "gaps": gaps,
        "logs": logs,
    }


@app.get("/api/meal-plans")
def get_meal_plans() -> List[dict]:
    user = fetch_one("SELECT * FROM users ORDER BY user_id DESC LIMIT 1")
    plans = fetch_all("SELECT * FROM meal_plans ORDER BY plan_id")
    gaps = []
    if user:
        today = date.today().isoformat()
        logs = fetch_all("SELECT * FROM meal_logs WHERE user_id = ? AND log_date = ?", (user["user_id"], today))
        totals = {
            "protein_g": sum(r["protein_g"] for r in logs),
            "iron_mg": sum(r["iron_mg"] for r in logs),
            "calcium_mg": sum(r["calcium_mg"] for r in logs),
            "fibre_g": sum(r["fibre_g"] for r in logs),
        }
        gaps = [g["nutrient_key"] for g in detect_nutrient_gaps(totals, user["sex"])]

    result = []
    for p in plans:
        focus = [x.strip() for x in p["focus_nutrients"].split(",") if x.strip()]
        overlap = len(set(focus) & set(gaps))
        result.append({
            **p,
            "meals": json.loads(p["meals_json"]),
            "gap_match_count": overlap,
        })

    result.sort(key=lambda x: (-x["gap_match_count"], x["approx_daily_inr"]))
    return result


@app.patch("/api/reminders/{reminder_id}")
def toggle_reminder(reminder_id: int, payload: ReminderToggleInput) -> dict:
    row = fetch_one("SELECT * FROM reminders WHERE reminder_id = ?", (reminder_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Reminder not found")
    conn = get_connection()
    conn.execute("UPDATE reminders SET enabled = ? WHERE reminder_id = ?", (1 if payload.enabled else 0, reminder_id))
    conn.commit()
    conn.close()
    return {"reminder_id": reminder_id, "enabled": payload.enabled}


@app.get("/api/progress")
def get_progress() -> List[dict]:
    user = fetch_one("SELECT * FROM users ORDER BY user_id DESC LIMIT 1")
    if not user:
        return []
    return fetch_all(
        "SELECT * FROM progress_entries WHERE user_id = ? ORDER BY entry_date ASC LIMIT 14",
        (user["user_id"],),
    )


@app.post("/api/demo-seed")
def seed_demo_data() -> dict:
    bmi, bmi_cat = calculate_bmi(65, 170)
    cal = calculate_calorie_target(65, 170, 20, "male", "lightly_active", "maintain")

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM meal_logs")
    cur.execute("DELETE FROM reminders")
    cur.execute("DELETE FROM progress_entries")
    cur.execute("DELETE FROM users")

    cur.execute(
        """
        INSERT INTO users
        (name, age, sex, height_cm, weight_kg, activity_level, goal, bmi, bmi_category, bmr, tdee, calorie_target, water_glasses)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        ("Demo Student (Bengaluru)", 20, "male", 170.0, 65.0, "lightly_active", "maintain", bmi, bmi_cat, cal["bmr"], cal["tdee"], cal["calorie_target"], 5),
    )
    user_id = cur.lastrowid

    cur.executemany(
        "INSERT INTO reminders (user_id, reminder_type, scheduled_time, label, enabled) VALUES (?, ?, ?, ?, ?)",
        [
            (user_id, "water", "09:00", "Hydration check (glass of water)", 1),
            (user_id, "sleep", "22:30", "Wind-down & 7-8h sleep reminder", 1),
            (user_id, "activity", "17:30", "20-min brisk walk / stretch", 1),
        ],
    )

    foods = {r["name"]: r for r in cur.execute("SELECT * FROM foods").fetchall()}
    today = date.today()
    demo_calories = [1890, 2040, 1780, 2150, 1960, 2090, 1420]
    demo_weights = [65.6, 65.5, 65.4, 65.3, 65.2, 65.1, 65.0]
    demo_water = [6, 7, 5, 8, 6, 7, 5]

    for i in range(7):
        d_str = (today - timedelta(days=6 - i)).isoformat()
        cur.execute(
            "INSERT INTO progress_entries (user_id, entry_date, weight_kg, calories_kcal, water_glasses) VALUES (?, ?, ?, ?, ?)",
            (user_id, d_str, demo_weights[i], demo_calories[i], demo_water[i]),
        )

    today_str = today.isoformat()
    sample_logs = [
        ("Breakfast", "Idli (steamed)", 150),
        ("Breakfast", "Sambar (lentil & veg)", 100),
        ("Lunch", "Ragi Mudde (finger millet ball)", 200),
        ("Lunch", "Toor Dal (boiled)", 120),
        ("Snack", "Banana (yelakki / Robusta)", 120),
    ]
    for meal_type, fname, qty in sample_logs:
        f = foods.get(fname)
        if f:
            sc = scale_nutrients(dict(f), qty)
            cur.execute(
                """
                INSERT INTO meal_logs
                (user_id, food_id, log_date, meal_type, quantity_g, energy_kcal, protein_g, carbs_g, fat_g, iron_mg, calcium_mg, fibre_g)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, f["food_id"], today_str, meal_type, qty, sc["energy_kcal"], sc["protein_g"], sc["carbs_g"], sc["fat_g"], sc["iron_mg"], sc["calcium_mg"], sc["fibre_g"]),
            )

    conn.commit()
    conn.close()
    return {"status": "demo_seeded", "user_id": user_id}
