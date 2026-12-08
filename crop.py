"""Combine the ML model's probabilities with transparent farm rules for water and land type."""
import joblib
import pandas as pd

from ml.features import ROOT

model = joblib.load(ROOT / "models" / "crop_model.joblib")

# Rough, hand-set assumptions. Replace with local agronomy data before real use.
HIGH_WATER = {"rice", "jute", "banana", "coconut", "papaya", "coffee"}
LOW_WATER = {"chickpea", "mothbeans", "mungbean", "blackgram", "lentil", "pigeonpeas", "pomegranate"}
NEEDS_DRAINAGE = {"chickpea", "lentil", "pomegranate", "apple", "grapes", "orange", "mango", "papaya"}


def recommend(data: dict) -> list[dict]:
    row = pd.DataFrame([{k: data[k] for k in model.feature_names_in_}])
    out = []
    for crop, p in zip(model.classes_, model.predict_proba(row)[0]):
        score, notes = float(p), []
        if data["water"] == "low" and crop in HIGH_WATER:
            score *= 0.2
            notes.append("needs more water than you have")
        elif data["water"] == "low" and crop in LOW_WATER:
            score *= 1.3
            notes.append("suits limited water")
        if data["land"] == "waterlogged" and crop in NEEDS_DRAINAGE:
            score *= 0.2
            notes.append("needs well-drained land")
        out.append({"crop": str(crop), "model_probability": round(float(p), 3), "score": score, "notes": notes})
    top = [r for r in sorted(out, key=lambda r: r["score"], reverse=True)[:3] if r["score"] >= 0.01]
    total = sum(r["score"] for r in top) or 1
    for r in top:
        share = r.pop("score") / total
        r["suggested_hectares"] = round(data["area_hectares"] * share, 2)
    return top
