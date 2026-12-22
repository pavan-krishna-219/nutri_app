from calculations import (
    calculate_bmi,
    calculate_bmr,
    calculate_calorie_target,
    detect_nutrient_gaps,
    scale_nutrients,
)


def test_report_worked_example():
    bmi, category = calculate_bmi(65, 170)
    assert bmi == 22.5
    assert category == "Normal range"

    result = calculate_calorie_target(
        weight_kg=65,
        height_cm=170,
        age=20,
        sex="male",
        activity_level="lightly_active",
        goal="maintain",
    )
    assert result["bmr"] == 1617.5
    assert result["tdee"] == 2224.0
    assert result["calorie_target"] == 2224.0


def test_asia_pacific_bmi_cutoffs():
    assert calculate_bmi(48, 170)[1] == "Underweight"
    assert calculate_bmi(62, 170)[1] == "Normal range"
    assert calculate_bmi(69, 170)[1] == "Overweight (at risk)"
    assert calculate_bmi(75, 170)[1] == "Obese"


def test_female_bmr_and_safe_floor():
    bmr = calculate_bmr(50, 155, 22, "female")
    assert bmr == 1197.8
    res = calculate_calorie_target(50, 155, 22, "female", "sedentary", "lose")
    assert res["calorie_target"] == 1200.0


def test_portion_scaling_and_gap_detection():
    ragi_dosa = {
        "energy_kcal": 180,
        "protein_g": 4.8,
        "carbs_g": 34.0,
        "fat_g": 2.8,
        "iron_mg": 2.4,
        "calcium_mg": 140.0,
        "fibre_g": 3.5,
    }
    scaled = scale_nutrients(ragi_dosa, 150)
    assert scaled["energy_kcal"] == 270.0
    assert scaled["calcium_mg"] == 210.0

    gaps = detect_nutrient_gaps(scaled, "male")
    gap_keys = {g["nutrient_key"] for g in gaps}
    assert "protein_g" in gap_keys
    assert "iron_mg" in gap_keys
