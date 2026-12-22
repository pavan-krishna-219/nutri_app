"""
Core nutrition calculations for the Healthy Nutrition App.
- BMI using WHO Asia-Pacific / Indian consensus cut-offs
- BMR & TDEE using Mifflin-St Jeor equation
- Daily nutrient gap detection against ICMR-NIN reference targets
"""

from typing import Dict, List, Tuple

ACTIVITY_FACTORS: Dict[str, float] = {
    "sedentary": 1.2,
    "lightly_active": 1.375,
    "moderately_active": 1.55,
    "very_active": 1.725,
}

NUTRIENT_TARGETS: Dict[str, Dict[str, float]] = {
    "male": {
        "protein_g": 54.0,
        "iron_mg": 19.0,
        "calcium_mg": 1000.0,
        "fibre_g": 30.0,
    },
    "female": {
        "protein_g": 46.0,
        "iron_mg": 29.0,
        "calcium_mg": 1000.0,
        "fibre_g": 25.0,
    },
}


def calculate_bmi(weight_kg: float, height_cm: float) -> Tuple[float, str]:
    """Return (bmi_rounded_1dp, asia_pacific_category)."""
    if weight_kg <= 0 or height_cm <= 0:
        raise ValueError("Weight and height must be positive numbers.")

    height_m = height_cm / 100.0
    bmi = round(weight_kg / (height_m ** 2), 1)

    if bmi < 18.5:
        category = "Underweight"
    elif bmi <= 22.9:
        category = "Normal range"
    elif bmi <= 24.9:
        category = "Overweight (at risk)"
    else:
        category = "Obese"

    return bmi, category


def calculate_bmr(weight_kg: float, height_cm: float, age: int, sex: str) -> float:
    """Mifflin-St Jeor Basal Metabolic Rate (kcal/day)."""
    sex_norm = sex.strip().lower()
    base = (10.0 * weight_kg) + (6.25 * height_cm) - (5.0 * age)
    if sex_norm == "male":
        return round(base + 5.0, 1)
    if sex_norm == "female":
        return round(base - 161.0, 1)
    return round(base - 78.0, 1)


def calculate_calorie_target(
    weight_kg: float,
    height_cm: float,
    age: int,
    sex: str,
    activity_level: str,
    goal: str,
) -> Dict[str, float]:
    """Return BMR, TDEE, and goal-adjusted daily calorie target with safe floors."""
    bmr = calculate_bmr(weight_kg, height_cm, age, sex)
    factor = ACTIVITY_FACTORS.get(activity_level.strip().lower(), 1.2)
    tdee = round(bmr * factor)

    goal_norm = goal.strip().lower()
    if goal_norm == "lose":
        target = tdee - 500
    elif goal_norm == "gain":
        target = tdee + 300
    else:
        target = tdee

    min_floor = 1200 if sex.strip().lower() == "female" else 1500
    target = max(target, min_floor)

    return {
        "bmr": bmr,
        "tdee": float(tdee),
        "calorie_target": float(target),
    }


def scale_nutrients(food_per_100g: Dict[str, float], quantity_g: float) -> Dict[str, float]:
    """Scale per-100g IFCT nutrient values to the logged portion size."""
    factor = max(quantity_g, 0.0) / 100.0
    keys = ["energy_kcal", "protein_g", "carbs_g", "fat_g", "iron_mg", "calcium_mg", "fibre_g"]
    return {k: round(float(food_per_100g.get(k, 0.0)) * factor, 1) for k in keys}


def detect_nutrient_gaps(daily_totals: Dict[str, float], sex: str) -> List[Dict[str, object]]:
    """Compare daily nutrient intake against ICMR-NIN awareness targets (<75% flagged)."""
    sex_key = "female" if sex.strip().lower() == "female" else "male"
    targets = NUTRIENT_TARGETS[sex_key]

    labels = {
        "protein_g": ("Protein", "g", "Add dal, sambar, sprouts, groundnuts, or curd."),
        "iron_mg": ("Iron", "mg", "Include ragi, leafy palya, pulses, and pair with lemon or guava."),
        "calcium_mg": ("Calcium", "mg", "Add ragi mudde/dosa, curd, buttermilk, or milk."),
        "fibre_g": ("Fibre", "g", "Prefer millets (ragi/jowar), whole pulses, and seasonal vegetables."),
    }

    gaps: List[Dict[str, object]] = []
    for key, target_val in targets.items():
        actual = float(daily_totals.get(key, 0.0))
        pct = round((actual / target_val) * 100, 1) if target_val > 0 else 100.0
        if pct < 75.0:
            name, unit, suggestion = labels[key]
            gaps.append({
                "nutrient_key": key,
                "name": name,
                "actual": round(actual, 1),
                "target": target_val,
                "unit": unit,
                "percent_met": pct,
                "suggestion": suggestion,
            })

    return gaps