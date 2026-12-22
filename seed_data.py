import json
from typing import Any, Dict, List

FOODS_SEED: List[Dict[str, Any]] = [
    {"name": "Idli (steamed)", "local_name": "Idli", "category": "Breakfast", "energy_kcal": 156, "protein_g": 4.9, "carbs_g": 32.5, "fat_g": 0.4, "iron_mg": 1.2, "calcium_mg": 26, "fibre_g": 1.8, "cost_tier": "Low", "approx_price_inr": 15},
    {"name": "Sambar (lentil & veg)", "local_name": "Sambar", "category": "Sides", "energy_kcal": 72, "protein_g": 3.4, "carbs_g": 11.2, "fat_g": 1.5, "iron_mg": 1.9, "calcium_mg": 42, "fibre_g": 3.1, "cost_tier": "Low", "approx_price_inr": 15},
    {"name": "Ragi Dosa", "local_name": "Ragi Dose", "category": "Breakfast", "energy_kcal": 185, "protein_g": 4.8, "carbs_g": 33.8, "fat_g": 3.2, "iron_mg": 2.6, "calcium_mg": 165, "fibre_g": 3.8, "cost_tier": "Low", "approx_price_inr": 20},
    {"name": "Ragi Mudde (finger millet ball)", "local_name": "Ragi Mudde", "category": "Staple", "energy_kcal": 172, "protein_g": 3.9, "carbs_g": 36.2, "fat_g": 0.9, "iron_mg": 2.9, "calcium_mg": 210, "fibre_g": 4.4, "cost_tier": "Low", "approx_price_inr": 15},
    {"name": "Cooked White Rice", "local_name": "Anna", "category": "Staple", "energy_kcal": 130, "protein_g": 2.4, "carbs_g": 28.6, "fat_g": 0.2, "iron_mg": 0.4, "calcium_mg": 9, "fibre_g": 0.6, "cost_tier": "Low", "approx_price_inr": 12},
    {"name": "Toor Dal (boiled)", "local_name": "Togari Bele", "category": "Protein", "energy_kcal": 118, "protein_g": 7.2, "carbs_g": 19.4, "fat_g": 0.8, "iron_mg": 2.3, "calcium_mg": 38, "fibre_g": 4.2, "cost_tier": "Low", "approx_price_inr": 18},
    {"name": "Palak Palya (spinach stir-fry)", "local_name": "Soppu Palya", "category": "Vegetables", "energy_kcal": 85, "protein_g": 4.1, "carbs_g": 7.6, "fat_g": 4.2, "iron_mg": 4.5, "calcium_mg": 135, "fibre_g": 4.8, "cost_tier": "Low", "approx_price_inr": 15},
    {"name": "Curd (set yogurt)", "local_name": "Mosaru", "category": "Dairy", "energy_kcal": 65, "protein_g": 3.5, "carbs_g": 4.7, "fat_g": 3.4, "iron_mg": 0.1, "calcium_mg": 149, "fibre_g": 0.0, "cost_tier": "Low", "approx_price_inr": 12},
    {"name": "Buttermilk (spiced)", "local_name": "Majjige", "category": "Beverage", "energy_kcal": 32, "protein_g": 1.3, "carbs_g": 4.2, "fat_g": 1.0, "iron_mg": 0.1, "calcium_mg": 55, "fibre_g": 0.0, "cost_tier": "Low", "approx_price_inr": 10},
    {"name": "Banana (yelakki / Robusta)", "local_name": "Bale Hannu", "category": "Fruit", "energy_kcal": 95, "protein_g": 1.2, "carbs_g": 23.0, "fat_g": 0.3, "iron_mg": 0.4, "calcium_mg": 12, "fibre_g": 2.6, "cost_tier": "Low", "approx_price_inr": 10},
    {"name": "Guava", "local_name": "Seebe Hannu", "category": "Fruit", "energy_kcal": 68, "protein_g": 2.5, "carbs_g": 14.3, "fat_g": 0.9, "iron_mg": 0.5, "calcium_mg": 18, "fibre_g": 5.4, "cost_tier": "Low", "approx_price_inr": 12},
    {"name": "Roasted Groundnuts", "local_name": "Kadle Beeja", "category": "Snack", "energy_kcal": 567, "protein_g": 25.8, "carbs_g": 16.1, "fat_g": 49.2, "iron_mg": 4.6, "calcium_mg": 92, "fibre_g": 8.5, "cost_tier": "Low", "approx_price_inr": 15},
    {"name": "Sprouted Moong Salad", "local_name": "Hesaru Kalu Molake", "category": "Protein", "energy_kcal": 105, "protein_g": 7.6, "carbs_g": 17.8, "fat_g": 0.5, "iron_mg": 3.1, "calcium_mg": 46, "fibre_g": 5.0, "cost_tier": "Low", "approx_price_inr": 15},
    {"name": "Jowar Roti", "local_name": "Jolada Rotti", "category": "Staple", "energy_kcal": 162, "protein_g": 4.9, "carbs_g": 32.8, "fat_g": 1.2, "iron_mg": 2.1, "calcium_mg": 28, "fibre_g": 4.6, "cost_tier": "Low-Medium", "approx_price_inr": 18},
    {"name": "Wheat Chapati", "local_name": "Chapathi", "category": "Staple", "energy_kcal": 245, "protein_g": 7.9, "carbs_g": 46.2, "fat_g": 3.1, "iron_mg": 2.7, "calcium_mg": 34, "fibre_g": 5.2, "cost_tier": "Low-Medium", "approx_price_inr": 15},
    {"name": "Mixed Vegetable Curry", "local_name": "Tarakaari Gojju", "category": "Vegetables", "energy_kcal": 96, "protein_g": 2.6, "carbs_g": 12.5, "fat_g": 3.8, "iron_mg": 1.5, "calcium_mg": 52, "fibre_g": 3.4, "cost_tier": "Low-Medium", "approx_price_inr": 20},
    {"name": "Boiled Egg", "local_name": "Motte", "category": "Protein", "energy_kcal": 155, "protein_g": 12.6, "carbs_g": 1.1, "fat_g": 10.6, "iron_mg": 1.8, "calcium_mg": 56, "fibre_g": 0.0, "cost_tier": "Low", "approx_price_inr": 14},
    {"name": "Upma (rava & veggies)", "local_name": "Uppittu", "category": "Breakfast", "energy_kcal": 168, "protein_g": 4.2, "carbs_g": 27.5, "fat_g": 4.5, "iron_mg": 1.4, "calcium_mg": 24, "fibre_g": 2.3, "cost_tier": "Low", "approx_price_inr": 20},
]

MEAL_PLANS_SEED: List[Dict[str, Any]] = [
    {
        "title": "Budget South Indian Balanced Day (₹80–110)",
        "goal": "maintain",
        "calorie_range": "1800–2250 kcal",
        "cost_tier": "Low",
        "approx_daily_inr": 95,
        "focus_nutrients": "iron_mg,calcium_mg,protein_g,fibre_g",
        "meals_json": json.dumps([
            {"meal": "Breakfast", "item": "Ragi Dosa + Sambar", "portion": "2 dosas + 100g", "cost_inr": 25},
            {"meal": "Mid-morning", "item": "Guava / Banana", "portion": "1 medium", "cost_inr": 12},
            {"meal": "Lunch", "item": "Ragi Mudde + Toor Dal + Palak Palya + Curd", "portion": "1 ball + 150g", "cost_inr": 35},
            {"meal": "Evening", "item": "Roasted Groundnuts + Buttermilk", "portion": "30g + 200ml", "cost_inr": 13},
            {"meal": "Dinner", "item": "Jowar Roti + Mixed Veg Curry", "portion": "2 rotis + 120g", "cost_inr": 25},
        ]),
    },
    {
        "title": "Hostel High-Protein & Iron Saver (₹90–120)",
        "goal": "gain",
        "calorie_range": "2250–2650 kcal",
        "cost_tier": "Low-Medium",
        "approx_daily_inr": 110,
        "focus_nutrients": "protein_g,iron_mg",
        "meals_json": json.dumps([
            {"meal": "Breakfast", "item": "Idli + Sambar + Boiled Egg", "portion": "3 idlis + 1 egg", "cost_inr": 32},
            {"meal": "Lunch", "item": "Cooked Rice + Toor Dal + Palak Palya + Curd", "portion": "200g + 150g", "cost_inr": 38},
            {"meal": "Evening", "item": "Sprouted Moong Salad", "portion": "120g", "cost_inr": 15},
            {"meal": "Dinner", "item": "Wheat Chapati + Mixed Veg Curry + Curd", "portion": "3 rotis", "cost_inr": 25},
        ]),
    },
    {
        "title": "Light Portion & Fibre Deficit Plan (₹75–100)",
        "goal": "lose",
        "calorie_range": "1500–1900 kcal",
        "cost_tier": "Low",
        "approx_daily_inr": 85,
        "focus_nutrients": "fibre_g,calcium_mg",
        "meals_json": json.dumps([
            {"meal": "Breakfast", "item": "Upma + Buttermilk", "portion": "150g + 200ml", "cost_inr": 25},
            {"meal": "Lunch", "item": "Jowar Roti + Palak Palya + Curd", "portion": "2 rotis + 120g", "cost_inr": 35},
            {"meal": "Snack", "item": "Guava", "portion": "1 fruit", "cost_inr": 12},
            {"meal": "Dinner", "item": "Ragi Mudde + Sambar", "portion": "1 ball + 120g", "cost_inr": 25},
        ]),
    },
]

TIPS_SEED: List[Dict[str, str]] = [
    {"nutrient": "Iron", "why_it_matters": "Needed for healthy blood; low intake contributes to anemia.", "local_sources": "Ragi, pulses, palak/leafy vegetables, groundnuts", "awareness_tip": "Pair iron-rich meals with a vitamin C source such as lemon or guava."},
    {"nutrient": "Calcium", "why_it_matters": "Supports strong bones, teeth, and muscle signaling.", "local_sources": "Ragi mudde/dosa, milk, curd, buttermilk", "awareness_tip": "Include ragi or dairy daily to meet bone-health needs."},
    {"nutrient": "Vitamin B12", "why_it_matters": "Supports nerve function and red blood cell formation.", "local_sources": "Milk, curd, eggs, and fortified foods", "awareness_tip": "Strict vegetarians should consult a doctor or dietitian about testing/supplements."},
    {"nutrient": "Vitamin D", "why_it_matters": "Helps the body absorb calcium and maintain bone health.", "local_sources": "Safe morning sunlight exposure; limited food sources", "awareness_tip": "Get brief, safe outdoor sunlight and ask a clinician before supplementing."},
    {"nutrient": "Fibre", "why_it_matters": "Supports digestion, gut health, and steady fullness.", "local_sources": "Millets (ragi, jowar), whole pulses, vegetables, guava", "awareness_tip": "Choose whole grains and vegetables over refined snacks."},
    {"nutrient": "Water", "why_it_matters": "Maintains hydration, focus, energy, and temperature balance.", "local_sources": "Drinking water, spiced buttermilk, tender coconut water", "awareness_tip": "Sip regularly through the day instead of waiting for thirst."},
]


def seed_reference_data(conn) -> None:
    cur = conn.cursor()

    for f in FOODS_SEED:
        cur.execute(
            """
            INSERT OR IGNORE INTO foods
            (name, local_name, category, energy_kcal, protein_g, carbs_g, fat_g, iron_mg, calcium_mg, fibre_g, cost_tier, approx_price_inr)
            VALUES (:name, :local_name, :category, :energy_kcal, :protein_g, :carbs_g, :fat_g, :iron_mg, :calcium_mg, :fibre_g, :cost_tier, :approx_price_inr)
            """,
            f,
        )

    existing_plans = cur.execute("SELECT COUNT(*) FROM meal_plans").fetchone()[0]
    if existing_plans == 0:
        for p in MEAL_PLANS_SEED:
            cur.execute(
                """
                INSERT INTO meal_plans (title, goal, calorie_range, cost_tier, approx_daily_inr, focus_nutrients, meals_json)
                VALUES (:title, :goal, :calorie_range, :cost_tier, :approx_daily_inr, :focus_nutrients, :meals_json)
                """,
                p,
            )

    for t in TIPS_SEED:
        cur.execute(
            """
            INSERT OR IGNORE INTO tips (nutrient, why_it_matters, local_sources, awareness_tip)
            VALUES (:nutrient, :why_it_matters, :local_sources, :awareness_tip)
            """,
            t,
        )

    conn.commit()
