
from pathlib import Path

import pandas as pd
import numpy as np

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from pydantic import BaseModel, Field
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "rental_listings_demo.csv"

app = FastAPI(
    title="RentFair Yerevan API",
    version="0.1.0",
    description="Rental price estimation prototype for Yerevan."
)

app.mount(
    "/static",
    StaticFiles(directory=ROOT / "static"),
    name="static"
)

templates = Jinja2Templates(directory=ROOT / "templates")


DISTRICT_BASE = {
    "Kentron": 6500,
    "Arabkir": 4800,
    "Davtashen": 3600,
    "Ajapnyak": 3300,
    "Avan": 3200,
    "Nor Nork": 3100,
    "Shengavit": 3000,
    "Erebuni": 2900,
    "Malatia-Sebastia": 3000,
    "Nork-Marash": 3700,
    "Kanaker-Zeytun": 3400,
    "Nubarashen": 2200
}

FEATURES = ["district_code", "rooms", "area_sqm"]

df = pd.read_csv(DATA_PATH)

district_names = sorted(df["district"].unique())

district_to_code = {
    name: i for i, name in enumerate(district_names)
}

df["district_code"] = df["district"].map(district_to_code)

X = df[FEATURES]
y = df["monthly_rent_amd"]

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

model = RandomForestRegressor(
    n_estimators=180,
    random_state=42,
    min_samples_leaf=2
)

model.fit(X_train, y_train)

MODEL_MAE = float(
    mean_absolute_error(y_test, model.predict(X_test))
)

MODEL_R2 = float(
    r2_score(y_test, model.predict(X_test))
)


class EstimateRequest(BaseModel):
    district: str
    rooms: int = Field(ge=1, le=10)
    area_sqm: float = Field(gt=10, le=500)
    advertised_rent_amd: float = Field(gt=0)


def predict_fair_price(
    district: str,
    rooms: int,
    area_sqm: float
) -> float:

    if district not in district_to_code:
        raise HTTPException(
            status_code=400,
            detail="Unknown district."
        )

    features = pd.DataFrame([{
        "district_code": district_to_code[district],
        "rooms": rooms,
        "area_sqm": area_sqm
    }])

    return float(model.predict(features)[0])


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "districts": sorted(DISTRICT_BASE.keys())
        }
    )


@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "message": "RentFair Yerevan API is running"
    }


@app.get("/api/districts")
def get_districts():

    return {
        "districts": sorted(DISTRICT_BASE.keys())
    }


@app.get("/api/market-summary")
def market_summary():

    return {
        "listings_count": int(len(df)),
        "average_rent_amd": round(
            float(df["monthly_rent_amd"].mean())
        ),
        "median_rent_amd": round(
            float(df["monthly_rent_amd"].median())
        ),
        "districts_count": int(df["district"].nunique()),
        "model_mae_amd": round(MODEL_MAE),
        "model_r2": round(MODEL_R2, 3),
        "data_note": (
            "Synthetic demonstration dataset; "
            "replace with verified rental listings."
        )
    }


@app.get("/api/district-stats")
def district_stats():

    result = (
        df.groupby("district")["monthly_rent_amd"]
        .agg(["count", "mean", "median", "std"])
        .reset_index()
    )

    return {
        "districts": [
            {
                "district": r["district"],
                "listings": int(r["count"]),
                "average_rent_amd": round(float(r["mean"])),
                "median_rent_amd": round(float(r["median"])),
                "std_dev_amd": round(float(r["std"] or 0))
            }
            for _, r in result.iterrows()
        ]
    }


@app.post("/api/estimate")
def estimate(req: EstimateRequest):

    fair = predict_fair_price(
        req.district,
        req.rooms,
        req.area_sqm
    )

    difference = (
        (req.advertised_rent_amd - fair) / fair * 100
    )

    district_data = df[
        df["district"] == req.district
    ]["monthly_rent_amd"]

    z_score = (
        (req.advertised_rent_amd - district_data.mean())
        / district_data.std()
        if len(district_data) > 1 and district_data.std() > 0
        else 0
    )

    if difference > 20:
        assessment = "Significantly above estimated fair price"
        status = "high"

    elif difference < -20:
        assessment = "Significantly below estimated fair price"
        status = "low"

    else:
        assessment = "Within the estimated fair-price range"
        status = "fair"

    flags = []

    if abs(z_score) >= 2:
        flags.append(
            "Advertised price is statistically unusual for this district."
        )

    if req.advertised_rent_amd < 50000:
        flags.append(
            "Very low advertised rent: verify the listing and contact details."
        )

    return {
        "district": req.district,
        "estimated_fair_rent_amd": round(fair),
        "advertised_rent_amd": round(req.advertised_rent_amd),
        "difference_percent": round(difference, 1),
        "district_z_score": round(float(z_score), 2),
        "assessment": assessment,
        "status": status,
        "risk_flags": flags,
        "important_note": (
            "This is an experimental estimate, not a guarantee "
            "of market value or proof of fraud."
        )
    }
