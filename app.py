"""
CLV.AI  —  Customer Lifetime Value Prediction
Flask web application described in the project report
("Predicting Customer Lifetime Value with Machine Learning Using Python").

Routes:
    GET  /            Home / landing page
    GET  /signup       Create account form
    POST /signup       Register user
    GET  /login         Login form
    POST /login         Authenticate user
    GET  /logout         Clear session
    GET  /predict         Prediction form (login required)
    POST /predict         Run prediction, return JSON {clv, tier, ...}

Model:
    If model/clv_model.pkl (+ label encoders) exist, they are loaded and used
    for real predictions (train with:  python model/train.py).
    Otherwise the app transparently falls back to a deterministic formula
    so the app is fully functional out of the box with zero setup.
"""

import os
import json
import uuid
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "model")
USERS_FILE = os.path.join(BASE_DIR, "data", "users.json")

app = Flask(__name__)
app.secret_key = os.environ.get("CLV_SECRET_KEY", "clv_secret_key_change_me")

# ==============================================================
#  Try to load a real trained model. Fall back to a formula if
#  it hasn't been trained yet — the app still works either way.
# ==============================================================
MODEL = None
ENCODERS = {}
MODEL_LOADED = False

try:
    import joblib

    model_path = os.path.join(MODEL_DIR, "clv_model.pkl")
    if os.path.exists(model_path):
        MODEL = joblib.load(model_path)
        for name in ("le_gender", "le_city", "le_membership"):
            enc_path = os.path.join(MODEL_DIR, f"{name}.pkl")
            if os.path.exists(enc_path):
                ENCODERS[name] = joblib.load(enc_path)
        if len(ENCODERS) == 3:
            MODEL_LOADED = True
            print("[CLV.AI] Trained ML model loaded — using RandomForest/GBM predictions.")
except Exception as exc:  # pragma: no cover
    print(f"[CLV.AI] Could not load trained model ({exc}); using formula fallback.")

if not MODEL_LOADED:
    print("[CLV.AI] No trained model found — run 'python model/train.py' to enable it.")
    print("[CLV.AI] Using the built-in formula-based estimator for now.")


# ==============================================================
#  Simple JSON file "database" for users (swap for real DB in prod)
# ==============================================================
def _load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    return {}


def _save_users(users):
    os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)


# ==============================================================
#  Prediction logic
# ==============================================================
def predict_clv(payload: dict) -> float:
    """
    payload keys: gender, age, city, membership, items, rating, discount, days
    Returns predicted CLV as a float.
    """
    if MODEL_LOADED:
        try:
            gender_enc = ENCODERS["le_gender"].transform([payload["gender"]])[0]
            city_enc = ENCODERS["le_city"].transform([payload["city"]])[0]
            membership_enc = ENCODERS["le_membership"].transform([payload["membership"]])[0]
        except ValueError:
            # unseen category (e.g. a city not in the training set) -> fallback
            return _formula_predict(payload)

        import pandas as pd
        features = pd.DataFrame([{
            "Gender": gender_enc,
            "Age": payload["age"],
            "City": city_enc,
            "Membership Type": membership_enc,
            "Items Purchased": payload["items"],
            "Average Rating": payload["rating"],
            "Discount Applied": payload["discount"],
            "Days Since Last Purchase": payload["days"],
        }])
        pred = MODEL.predict(features)[0]
        return max(round(float(pred), 2), 50.0)

    return _formula_predict(payload)


def _formula_predict(payload: dict) -> float:
    """Deterministic fallback so the app works before a model is trained."""
    membership_mult = {"Gold": 1.6, "Silver": 1.25, "Bronze": 1.0}.get(payload["membership"], 1.0)
    gender_mult = 1.05 if payload["gender"] == "Female" else 1.0

    base = (
        payload["items"] * 118
        + payload["rating"] * 75
        + payload["age"] * 2.4
        - payload["days"] * 2.1
        + payload["discount"] * 40
    )
    clv = base * membership_mult * gender_mult
    return max(round(clv, 2), 50.0)


def tier_for(clv: float) -> str:
    if clv > 2000:
        return "Platinum"
    if clv > 1000:
        return "Gold"
    if clv > 400:
        return "Silver"
    return "Bronze"


TIER_MESSAGES = {
    "Platinum": "Your top-tier customer! VIP treatment, early access programs, and dedicated support are recommended.",
    "Gold": "A high-value customer. Prioritise loyalty perks and personalised offers to keep them engaged.",
    "Silver": "A steady, dependable customer. Targeted promotions can help grow their lifetime value.",
    "Bronze": "An early-stage or low-engagement customer. Consider onboarding nudges and welcome offers.",
}


# ==============================================================
#  Routes
# ==============================================================
@app.route("/")
def home():
    return render_template("home.html", user=session.get("user"), model_loaded=MODEL_LOADED)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        if not name or not email or not password:
            return jsonify({"success": False, "message": "All fields are required."})
        if len(password) < 4:
            return jsonify({"success": False, "message": "Password must be at least 4 characters."})

        users = _load_users()
        if email in users:
            return jsonify({"success": False, "message": "Email already registered."})

        users[email] = {
            "name": name,
            "password_hash": generate_password_hash(password),
            "created_at": datetime.now().isoformat(),
        }
        _save_users(users)

        session["user"] = {"email": email, "name": name}
        session["predictions"] = []
        return jsonify({"success": True, "redirect": url_for("predict")})

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        users = _load_users()
        user = users.get(email)
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"success": False, "message": "Invalid email or password."})

        session["user"] = {"email": email, "name": user["name"]}
        session.setdefault("predictions", [])
        return jsonify({"success": True, "redirect": url_for("predict")})

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/predict", methods=["GET", "POST"])
def predict():
    if not session.get("user"):
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            payload = {
                "gender": request.form.get("gender"),
                "age": int(request.form.get("age")),
                "city": request.form.get("city"),
                "membership": request.form.get("membership"),
                "items": int(request.form.get("items")),
                "rating": float(request.form.get("rating")),
                "discount": int(request.form.get("discount", 0)),
                "days": int(request.form.get("days")),
            }
            if not all([payload["gender"], payload["city"], payload["membership"]]):
                return jsonify({"success": False, "message": "Please fill in every field."})

            clv = predict_clv(payload)
            tier = tier_for(clv)

            record = {
                "id": str(uuid.uuid4())[:8],
                "time": datetime.now().strftime("%I:%M:%S %p"),
                "clv": clv,
                "tier": tier,
            }
            preds = session.get("predictions", [])
            preds.insert(0, record)
            session["predictions"] = preds[:5]

            return jsonify({
                "success": True,
                "clv": clv,
                "tier": tier,
                "message": TIER_MESSAGES[tier],
                "model_used": "ML Model" if MODEL_LOADED else "Formula Estimator",
                "recent": session["predictions"],
            })
        except (TypeError, ValueError) as exc:
            return jsonify({"success": False, "message": f"Invalid input: {exc}"})

    return render_template(
        "predict.html",
        user=session.get("user"),
        recent=session.get("predictions", []),
        model_loaded=MODEL_LOADED,
    )


@app.route("/health")
def health():
    return jsonify({"status": "ok", "model_loaded": MODEL_LOADED})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)
