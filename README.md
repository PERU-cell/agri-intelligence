# Agri Intelligence: Crop and Farmer Support Platform

Full-stack app: leaf disease detection, crop recommendation and a government scheme finder.

**Stack:** FastAPI, SQLAlchemy + SQLite, PyTorch (EfficientNet-B0), scikit-learn, HTML/CSS/JavaScript.

## Run
```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
Open http://127.0.0.1:8000 and register. API docs are at /docs.
The first leaf check downloads the pretrained backbone (about 21 MB) if it is missing.

Tests: `python -m pytest`

## Architecture
```
Browser -> FastAPI -> leaf model (EfficientNet-B0 features + logistic regression)
                   -> crop model (random forest) + water/land rules
                   -> SQLite: users, tokens, history, schemes
```

## Results
| Model | Data | Test accuracy |
|---|---|---|
| Leaf disease | PlantVillage subset: 5,700 images, 38 classes | 96.4% |
| Crop | Crop recommendation CSV: 2,200 rows, 22 crops | 99.5% |

## Limitations
- PlantVillage photos have plain backgrounds. Accuracy on real field photos will be much lower and is not measured here.
  The random split may also put similar photos in train and test.
- A non-leaf photo can still get a label; there is no "not a leaf" class.
- The crop data is very clean, which explains the high score. It has no wheat, sugarcane or many vegetables.
- Water, land and area handling are hand-written rules, not learned. Area is split in proportion to scores.
- Schemes are central schemes checked in December 2026, stored in `backend/schemes.json`. State schemes are not included.
  The file loads only into an empty database; delete `agri.db` after editing it.
- No login rate limiting; add it before any public deployment.

## Retrain
`python -m ml.train_crop` and `python -m ml.train_disease <PlantVillage>/raw/color`
(data: https://github.com/spMohanty/PlantVillage-Dataset)
