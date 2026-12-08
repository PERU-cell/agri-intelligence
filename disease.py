from functools import lru_cache

import joblib
from PIL import Image

from ml.features import ROOT, embed, load_backbone

THRESHOLD = 0.6


@lru_cache
def models():
    return load_backbone(), joblib.load(ROOT / "models" / "disease_head.joblib")


def predict(image: Image.Image) -> dict:
    net, clf = models()
    probs = clf.predict_proba(embed(net, [image]))[0]
    best = probs.argsort()[::-1][:3]
    top = []
    for i in best:
        plant, condition = clf.classes_[i].split("___")
        top.append({"plant": plant.replace("_", " "), "condition": condition.replace("_", " ").strip(),
                    "confidence": round(float(probs[i]), 3)})
    sure = top[0]["confidence"] >= THRESHOLD
    advice = ("Confirm with a local agriculture officer (Kisan Call Centre 1800-180-1551) before spraying."
              if sure else "Not confident. Retake a close, well-lit photo of one leaf, or ask an expert.")
    return {"confident": sure, "predictions": top, "advice": advice}
