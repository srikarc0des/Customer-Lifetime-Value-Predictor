# CLV.AI — Customer Lifetime Value Prediction

A complete, working implementation of **"Predicting Customer Lifetime Value with
Machine Learning Using Python"** — a Flask web app with signup/login, a
real trainable ML model (RandomForest / Gradient Boosting / Linear
Regression), and an interactive CLV predictor UI.

```
Dataset → Preprocessing → Feature Engineering (RFM) → Model Training
        → Evaluation → Web App (Flask) → Live Prediction & Segmentation
```

## Features

- 🔐 Signup / Login with hashed passwords (file-based store, swap for a real DB anytime)
- 🤖 Trainable ML model — RandomForest, Gradient Boosting & Linear Regression are compared automatically, best one is kept
- 🧮 Zero-setup fallback — works immediately with a formula-based estimator even before you train a model
- 🎯 Automatic segmentation into **Bronze / Silver / Gold / Platinum** tiers
- 📊 Recent predictions tracked per session
- ✅ Test suite (`pytest`)

## Project structure

```
clv-app/
├── app.py                  Flask application (routes, auth, predictions)
├── requirements.txt
├── test_app.py              pytest smoke tests
├── data/
│   ├── generate_dataset.py   creates a synthetic e-commerce dataset
│   └── customer_behavior.csv (generated — gitignored)
├── model/
│   ├── train.py               trains & saves the CLV model
│   ├── clv_model.pkl           (generated — gitignored)
│   ├── le_gender.pkl            (generated — gitignored)
│   ├── le_city.pkl               (generated — gitignored)
│   └── le_membership.pkl          (generated — gitignored)
├── templates/               Jinja2 HTML (home, signup, login, predict)
└── static/
    ├── css/style.css
    └── js/{auth.js, predict.js}
```

## Quick start

```bash
git clone <your-repo-url>
cd clv-app

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

# 1. Generate a training dataset
python data/generate_dataset.py

# 2. Train the CLV model (compares 3 algorithms, keeps the best)
python model/train.py

# 3. Run the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

> Skipping steps 1–2 is fine — the app auto-detects there's no trained model
> and transparently uses a deterministic formula estimator instead, so it's
> always demoable.

## Using your own dataset

Replace `data/customer_behavior.csv` with your own file containing these
columns, then re-run `python model/train.py`:

```
Gender, Age, City, Membership Type, Items Purchased,
Average Rating, Discount Applied, Days Since Last Purchase, CLV
```

## Running tests

```bash
python -m pytest test_app.py -v
```

## Tech stack

Python 3.10+ · Flask · scikit-learn · pandas · NumPy · vanilla HTML/CSS/JS

## Deploying

Any WSGI host works (Render, Railway, PythonAnywhere, Heroku, a VPS with
gunicorn). Example with gunicorn:

```bash
pip install gunicorn
gunicorn app:app --bind 0.0.0.0:$PORT
```

Set a real `CLV_SECRET_KEY` environment variable in production.

## License

Built for academic / educational purposes as part of a B.Tech major project.
