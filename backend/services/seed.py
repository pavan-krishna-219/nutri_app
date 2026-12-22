import json
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Food, MealLog, MealPlan, ProgressEntry, Reminder, Tip, User
from backend.services.calculations import calculate_bmi, calculate_calorie_target, scale_nutrients

FOODS_SEED = [
    ("Idli (steamed)", "Idli", "Breakfast", 156, 4.9, 32.5, 0.4, 1.2, 26, 1.8, "Low", 15, "IFCT-B01"),
    ("Sambar (lentil & veg)", "Sambar", "Sides", 72, 3.4, 11.2, 1.5, 1.9, 42, 3.1, "Low", 15, "IFCT-S02"),
    ("Ragi Dosa", "Ragi Dose", "Breakfast", 185, 4.8, 33.8, 3.2, 2.6, 165, 3.8, "Low", 20, "IFCT-M03"),
    ("Ragi Mudde (finger millet ball)", "Ragi Mudde", "Staple", 172, 3.9, 36.2, 0.9, 2.9, 210, 4.4, "Low", 15, "IFCT-M01"),
    ("Cooked White Rice", "Anna", "Staple", 130, 2.4, 28.6, 0.2, 0.4, 9, 0.6, "Low", 12, "IFCT-C01"),
    ("Toor Dal (boiled)", "Togari Bele", "Protein", 118, 7.2, 19.4, 0.8, 2.3, 38, 4.2, "Low", 18, "IFCT-P01"),
    ("Palak Palya (spinach stir-fry)", "Soppu Palya", "Vegetables", 85, 4.1, 7.6, 4.2, 4.5, 135, 4.8, "Low", 15, "IFCT-V04"),
    ("Curd (set yogurt)", "Mosaru", "Dairy", 65, 3.5, 4.7, 3.4, 0.1, 149, 0.0, "Low", 12, "IFCT-D02"),
    ("Buttermilk (spiced)", "Majjige", "Beverage", 32, 1.3, 4.2, 1.0, 0.1, 55, 0.0, "Low", 10, "IFCT-D05"),
    ("Banana (yelakki / Robusta)", "Bale Hannu", "Fruit", 95, 1.2, 23.0, 0.3, 0.4, 12, 2.6, "Low", 10, "IFCT-F01"),
    ("Guava", "Seebe Hannu", "Fruit", 68, 2.5, 14.3, 0.9, 0.5, 18, 5.4, "Low", 12, "IFCT-F06"),
    ("Roasted Groundnuts", "Kadle Beeja", "Snack", 567, 25.8, 16.1, 49.2, 4.6, 92, 8.5, "Low", 15, "IFCT-N01"),
    ("Sprouted Moong Salad", "Hesaru Kalu Molake", "Protein", 105, 7.6, 17.8, 0.5, 3.1, 46, 5.0, "Low", 15, "IFCT-P07"),
    ("Jowar Roti", "Jolada Rotti", "Staple", 162, 4.9, 32.8, 1.2, 2.1, 28, 4.6, "Low-Medium", 18, "IFCT-M06"),
    ("Wheat Chapati", "Chapathi", "Staple", 245, 7.9, 46.2, 3.1, 2.7, 34, 5.2, "Low-Medium", 15, "IFCT-C08"),
    ("Mixed Vegetable Curry", "Tarakaari Gojju", "Vegetables", 96, 2.6, 12.5, 3.8, 1.5, 52, 3.4, "Low-Medium", 20, "IFCT-V11"),
    ("Boiled Egg", "Motte", "Protein", 155, 12.6, 1.1, 10.6, 1.8, 56, 0.0, "Low", 14, "IFCT-E01"),
    ("Upma (rava & veggies)", "Uppittu", "Breakfast", 168, 4.2, 27.5, 4.5, 1.4, 24, 2.3, "Low", 20, "IFCT-B09"),
]

MEAL_PLANS_SEED = [
    ("Budget South Indian Balanced Day (Rs 80-110)", "maintain", "1800-2250 kcal", "Low", 95, "iron_mg,calcium_mg,protein_g,fibre_g", [
        {"meal": "Breakfast", "item": "Ragi Dosa + Sambar", "portion": "2 dosas + 100g", "cost_inr": 25},
        {"meal": "Lunch", "item": "Ragi Mudde + Toor Dal + Palak Palya + Curd", "portion": "1 ball + 150g", "cost_inr": 35},
        {"meal": "Evening", "item": "Roasted Groundnuts + Buttermilk", "portion": "30g + 200ml", "cost_inr": 13},
        {"meal": "Dinner", "item": "Jowar Roti + Mixed Veg Curry", "portion": "2 rotis + 120g", "cost_inr": 25},
    ]),
    ("Hostel High-Protein & Iron Saver (Rs 90-120)", "gain", "2250-2650 kcal", "Low-Medium", 110, "protein_g,iron_mg", [
        {"meal": "Breakfast", "item": "Idli + Sambar + Boiled Egg", "portion": "3 idlis + 1 egg", "cost_inr": 32},
        {"meal": "Lunch", "item": "Cooked Rice + Toor Dal + Palak Palya + Curd", "portion": "200g + 150g", "cost_inr": 38},
        {"meal": "Evening", "item": "Sprouted Moong Salad", "portion": "120g", "cost_inr": 15},
        {"meal": "Dinner", "item": "Wheat Chapati + Mixed Veg Curry + Curd", "portion": "3 rotis", "cost_inr": 25},
    ]),
    ("Light Portion & Fibre Deficit Plan (Rs 75-100)", "lose", "1500-1900 kcal", "Low", 85, "fibre_g,calcium_mg", [
        {"meal": "Breakfast", "item": "Upma + Buttermilk", "portion": "150g + 200ml", "cost_inr": 25},
        {"meal": "Lunch", "item": "Jowar Roti + Palak Palya + Curd", "portion": "2 rotis + 120g", "cost_inr": 35},
        {"meal": "Dinner", "item": "Ragi Mudde + Sambar", "portion": "1 ball + 120g", "cost_inr": 25},
    ]),
]

TIPS_SEED = [
    ("Iron", "Needed for healthy blood; low intake contributes to anemia.", "Ragi, pulses, palak/leafy vegetables, groundnuts", "Pair iron-rich meals with vitamin C such as lemon or guava."),
    ("Calcium", "Supports strong bones, teeth, and muscle signaling.", "Ragi mudde/dosa, milk, curd, buttermilk", "Include ragi or dairy daily."),
    ("Vitamin B12", "Supports nerve function and red blood cell formation.", "Milk, curd, eggs, fortified foods", "Consult a clinician about testing or supplements if vegetarian."),
    ("Vitamin D", "Helps calcium absorption and bone health.", "Safe morning sunlight exposure", "Get brief outdoor sunlight and check with a doctor before supplementing."),
    ("Fibre", "Supports digestion and steady fullness.", "Millets (ragi, jowar), whole pulses, guava", "Prefer whole grains over refined snacks."),
    ("Water", "Maintains hydration, focus, and energy.", "Water, spiced buttermilk", "Sip steadily through the day."),
]


def seed_reference_data(db: Session) -> None:
    existing_foods = {row[0] for row in db.execute(select(Food.name)).all()}
    for row in FOODS_SEED:
        name, local_name, cat, kcal, pro, carb, fat, iron, calc, fib, tier, price, code = row
        if name not in existing_foods:
            db.add(Food(
                name=name, local_name=local_name, category=cat, energy_kcal=kcal,
                protein_g=pro, carbs_g=carb, fat_g=fat, iron_mg=iron, calcium_mg=calc,
                fibre_g=fib, cost_tier=tier, approx_price_inr=price, ifct_code=code,
            ))

    if db.execute(select(MealPlan.plan_id).limit(1)).first() is None:
        for title, goal, cal_range, tier, price, focus, meals in MEAL_PLANS_SEED:
            db.add(MealPlan(
                title=title, goal=goal, calorie_range=cal_range, cost_tier=tier,
                approx_daily_inr=price, focus_nutrients=focus, meals_json=json.dumps(meals),
            ))

    existing_tips = {row[0] for row in db.execute(select(Tip.nutrient)).all()}
    for nutrient, why, sources, tip in TIPS_SEED:
        if nutrient not in existing_tips:
            db.add(Tip(nutrient=nutrient, why_it_matters=why, local_sources=sources, awareness_tip=tip))

    db.commit()


def seed_demo_workspace(db: Session) -> int:
    seed_reference_data(db)
    db.query(MealLog).delete()
    db.query(Reminder).delete()
    db.query(ProgressEntry).delete()
    db.query(User).delete()
    db.commit()

    bmi, bmi_cat = calculate_bmi(65, 170)
    cal = calculate_calorie_target(65, 170, 20, "male", "lightly_active", "maintain")
    user = User(
        name="Demo Student (Bengaluru)", age=20, sex="male", height_cm=170.0, weight_kg=65.0,
        activity_level="lightly_active", goal="maintain", bmi=bmi, bmi_category=bmi_cat,
        bmr=cal["bmr"], tdee=cal["tdee"], calorie_target=cal["calorie_target"], water_glasses=5,
    )
    db.add(user)
    db.flush()

    db.add_all([
        Reminder(user_id=user.user_id, reminder_type="water", scheduled_time="09:00", label="Hydration check", enabled=1),
        Reminder(user_id=user.user_id, reminder_type="sleep", scheduled_time="22:30", label="Wind-down & 7-8h sleep", enabled=1),
        Reminder(user_id=user.user_id, reminder_type="activity", scheduled_time="17:30", label="20-min brisk walk / stretch", enabled=1),
    ])

    today = date.today()
    demo_cal = [1890, 2040, 1780, 2150, 1960, 2090, 1420]
    demo_wt = [65.6, 65.5, 65.4, 65.3, 65.2, 65.1, 65.0]
    demo_h2o = [6, 7, 5, 8, 6, 7, 5]
    for i in range(7):
        db.add(ProgressEntry(
            user_id=user.user_id, entry_date=(today - timedelta(days=6 - i)).isoformat(),
            weight_kg=demo_wt[i], calories_kcal=demo_cal[i], water_glasses=demo_h2o[i],
        ))

    foods = {f.name: f for f in db.execute(select(Food)).scalars().all()}
    for meal_type, fname, qty in [
        ("Breakfast", "Idli (steamed)", 150),
        ("Breakfast", "Sambar (lentil & veg)", 100),
        ("Lunch", "Ragi Mudde (finger millet ball)", 200),
        ("Lunch", "Toor Dal (boiled)", 120),
        ("Snack", "Banana (yelakki / Robusta)", 120),
    ]:
        f = foods.get(fname)
        if f:
            sc = scale_nutrients({
                "energy_kcal": f.energy_kcal, "protein_g": f.protein_g, "carbs_g": f.carbs_g,
                "fat_g": f.fat_g, "iron_mg": f.iron_mg, "calcium_mg": f.calcium_mg, "fibre_g": f.fibre_g,
            }, qty)
            db.add(MealLog(
                user_id=user.user_id, food_id=f.food_id, log_date=today.isoformat(),
                meal_type=meal_type, quantity_g=qty, **sc,
            ))

    db.commit()
    return user.user_id
