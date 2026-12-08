"""Train the crop recommender.  Usage: python -m ml.train_crop"""
import json

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

from ml.features import ROOT

df = pd.read_csv(ROOT / "ml" / "crop_recommendation.csv")
X, y = df.drop(columns="label"), df.label
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
model = RandomForestClassifier(n_estimators=150, random_state=42).fit(X_train, y_train)
pred = model.predict(X_test)
metrics = {"accuracy": round(accuracy_score(y_test, pred), 4),
           "macro_f1": round(f1_score(y_test, pred, average="macro"), 4)}
(ROOT / "models").mkdir(exist_ok=True)
joblib.dump(model, ROOT / "models" / "crop_model.joblib", compress=3)
(ROOT / "models" / "crop_metrics.json").write_text(json.dumps(metrics, indent=2))
print(metrics)
