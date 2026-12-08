"""Train the leaf disease classifier.  Usage: python -m ml.train_disease <PlantVillage>/raw/color"""
import json
import random
import sys
from pathlib import Path

import joblib
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

from ml.features import ROOT, embed, load_backbone

PER_CLASS = 150
random.seed(42)
net = load_backbone()
X, y = [], []
for folder in sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir()):
    files = sorted(folder.iterdir())
    files = random.sample(files, min(PER_CLASS, len(files)))
    for i in range(0, len(files), 32):
        X.append(embed(net, [Image.open(f) for f in files[i:i + 32]]))
    y += [folder.name] * len(files)
    print(folder.name, len(files), flush=True)
X = np.vstack(X)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
clf = LogisticRegression(C=0.5, max_iter=3000).fit(X_train, y_train)
pred = clf.predict(X_test)
metrics = {"classes": len(clf.classes_), "images": len(y), "test_images": len(y_test),
           "accuracy": round(accuracy_score(y_test, pred), 4),
           "macro_f1": round(f1_score(y_test, pred, average="macro"), 4)}
joblib.dump(clf, ROOT / "models" / "disease_head.joblib")
(ROOT / "models" / "disease_metrics.json").write_text(json.dumps(metrics, indent=2))
print(metrics)
