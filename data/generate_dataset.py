"""
generate_dataset.py
--------------------
Creates a synthetic e-commerce customer behaviour dataset used to train the
Customer Lifetime Value (CLV) model.

Columns:
    CustomerID, Gender, Age, City, Membership Type, Items Purchased,
    Average Rating, Discount Applied, Days Since Last Purchase,
    Total Spend  -> derived, used as the training target (CLV)

Run:
    python data/generate_dataset.py
Produces:
    data/customer_behavior.csv
"""

import numpy as np
import pandas as pd
import os

RANDOM_SEED = 42
N_ROWS = 3000

rng = np.random.default_rng(RANDOM_SEED)

CITIES = ["New York", "Los Angeles", "Chicago", "Houston", "Miami",
          "Seattle", "Boston", "Austin", "Denver", "San Francisco"]
MEMBERSHIPS = ["Bronze", "Silver", "Gold"]
MEMBERSHIP_WEIGHTS = [0.5, 0.3, 0.2]
GENDERS = ["Male", "Female"]


def generate():
    n = N_ROWS
    gender = rng.choice(GENDERS, size=n)
    age = rng.integers(18, 70, size=n)
    city = rng.choice(CITIES, size=n)
    membership = rng.choice(MEMBERSHIPS, size=n, p=MEMBERSHIP_WEIGHTS)
    items_purchased = rng.integers(1, 50, size=n)
    avg_rating = np.clip(rng.normal(3.6, 0.9, size=n), 1.0, 5.0).round(1)
    discount_applied = rng.choice([0, 1], size=n, p=[0.55, 0.45])
    days_since_last_purchase = rng.integers(1, 180, size=n)

    membership_mult = np.select(
        [membership == "Gold", membership == "Silver", membership == "Bronze"],
        [1.6, 1.25, 1.0],
    )
    gender_mult = np.where(gender == "Female", 1.05, 1.0)

    # Ground-truth-ish CLV generating function with realistic noise.
    base = (
        items_purchased * 118
        + avg_rating * 75
        + age * 2.4
        - days_since_last_purchase * 2.1
        + discount_applied * 40
    )
    clv = base * membership_mult * gender_mult
    noise = rng.normal(0, 120, size=n)
    clv = np.clip(clv + noise, 40, None).round(2)

    df = pd.DataFrame({
        "CustomerID": np.arange(1, n + 1),
        "Gender": gender,
        "Age": age,
        "City": city,
        "Membership Type": membership,
        "Items Purchased": items_purchased,
        "Average Rating": avg_rating,
        "Discount Applied": discount_applied,
        "Days Since Last Purchase": days_since_last_purchase,
        "CLV": clv,
    })
    return df


if __name__ == "__main__":
    df = generate()
    out_path = os.path.join(os.path.dirname(__file__), "customer_behavior.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} rows to {out_path}")
    print(df.head())
