# NutriTrace IN

A local-first nutrition tracking Progressive Web App (PWA) designed for Indian diets, pairing a Python FastAPI/SQLAlchemy backend with an iOS-inspired frosted glass frontend.

## Tech Stack
- **Backend:** FastAPI, Pydantic, SQLAlchemy 2.0, SQLite
- **Frontend:** HTML, Tailwind CSS, Vanilla JavaScript, Chart.js
- **Testing:** pytest, FastAPI `TestClient` (`httpx2`)

## Key Features
- **Nutrition Calculations:** Asia-Pacific BMI cutoffs, BMR with safe calorie floor, portion scaling, and nutrient gap detection.
- **Meal & Water Tracking:** Log daily meals, track hydration with an 8-segment water bar, and view live calorie/macro updates.
- **Progress & Trends:** 7-day calorie bar chart and weight trend line chart powered by `/api/progress` and Chart.js.
- **Local-First Storage:** Persists data locally in SQLite (`data/nutrition_app.db`) with idempotent demo seeding.
- **Isolated API Testing:** Uses `tmp_path` SQLite databases so running tests never mutates local demo data.

## Project Structure
```
nutri_app/
├── app.py                  # FastAPI entry point
├── backend/
│   ├── config.py           # App configuration
│   ├── db.py               # SQLAlchemy engine & session setup
│   ├── models.py           # Database models
│   ├── schemas.py          # Pydantic request/response schemas
│   ├── routers/            # health, meals, plans, profile, progress
│   └── services/           # calculations, demo seed logic
├── data/
│   └── nutrition_app.db    # Local SQLite database
├── static/
│   ├── index.html          # Main PWA UI
│   └── app.js              # Frontend state & API wiring
├── tests/
│   ├── test_api.py         # Isolated TestClient API tests
│   └── test_calculations.py# Core nutrition calculation tests
└── requirements.txt        # Python dependencies
```
## Quick Start (Windows PowerShell)

1. **Create and activate a virtual environment**
```
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
```

2. **Install dependencies**

```
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Open [http://127.0.0.1:8002](http://127.0.0.1:8002) in your browser (press Ctrl + F5 for a hard refresh).

## Running Tests

```
.\.venv\Scripts\python.exe -m pytest -v
```
Tests run against an isolated temporary SQLite database and do not modify data/nutrition_app.db.

## Core API Endpoints

GET /api/health — Service health check

POST /api/demo-seed — Populate sample demo data

GET /api/profile — Fetch user profile and targets

GET /api/progress — Retrieve calorie and weight trend entries

GET /api/export/meals.csv — Export logged meals as CSV (if enabled in router)
