"""
train.py
--------
Trains the Customer Lifetime Value (CLV) prediction model described in the
project report:
    Data Collection -> Preprocessing -> Feature Engineering (RFM) ->
    Train/Test Split -> Model Training -> Evaluation -> Save Artifacts

Run from the project root:
    python model/train.py

Produces (in model/):
    clv_model.pkl        trained RandomForestRegressor
    le_gender.pkl        LabelEncoder for Gender
    le_city.pkl          LabelEncoder for City
    le_membership.pkl    LabelEncoder for Membership Type
    metrics.json         evaluation metrics (R2, MAE, RMSE)
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "customer_behavior.csv")
MODEL_DIR = os.path.dirname(os.path.abspath(__file__))

FEATURE_COLUMNS = [
    "Gender", "Age", "City", "Membership Type",
    "Items Purchased", "Average Rating",
    "Discount Applied", "Days Since Last Purchase",
]
TARGET_COLUMN = "CLV"


def load_data():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(
            f"Dataset not found at {DATA_PATH}.\n"
            "Generate it first:  python data/generate_dataset.py"
        )
    return pd.read_csv(DATA_PATH)


def preprocess(df):
    """Clean missing values / duplicates and encode categorical features."""
    df = df.drop_duplicates().dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN]).copy()

    encoders = {}
    for col, name in [("Gender", "le_gender"), ("City", "le_city"),
                       ("Membership Type", "le_membership")]:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col])
        encoders[name] = le

    return df, encoders


def train_and_evaluate(df):
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    candidates = {
        "LinearRegression": LinearRegression(),
        "GradientBoosting": GradientBoostingRegressor(random_state=42),
        "RandomForest": RandomForestRegressor(
            n_estimators=300, max_depth=12, random_state=42, n_jobs=-1
        ),
    }

    best_name, best_model, best_r2 = None, None, -np.inf
    results = {}

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        r2 = r2_score(y_test, preds)
        mae = mean_absolute_error(y_test, preds)
        rmse = mean_squared_error(y_test, preds) ** 0.5
        results[name] = {"r2": round(r2, 4), "mae": round(mae, 2), "rmse": round(rmse, 2)}
        print(f"{name:18s}  R2={r2:.4f}  MAE={mae:.2f}  RMSE={rmse:.2f}")
        if r2 > best_r2:
            best_name, best_model, best_r2 = name, model, r2

    print(f"\nBest model: {best_name} (R2={best_r2:.4f})")
    return best_name, best_model, results


def main():
    df = load_data()
    df, encoders = preprocess(df)
    best_name, best_model, results = train_and_evaluate(df)

    joblib.dump(best_model, os.path.join(MODEL_DIR, "clv_model.pkl"))
    for fname, enc in encoders.items():
        joblib.dump(enc, os.path.join(MODEL_DIR, f"{fname}.pkl"))

    with open(os.path.join(MODEL_DIR, "metrics.json"), "w") as f:
        json.dump({"best_model": best_name, "results": results}, f, indent=2)

    print(f"\nSaved model + encoders to {MODEL_DIR}/")


if __name__ == "__main__":
    main()
