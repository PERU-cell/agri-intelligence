import io
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient
from PIL import Image

from backend.main import app

FARM = dict(N=90, P=42, K=43, ph=6.5, temperature=21, humidity=82, rainfall=203,
            water="high", land="well_drained", area_hectares=2)


def test_full_flow():
    with TestClient(app) as c:
        assert c.post("/api/crop", json=FARM).status_code == 401
        creds = {"username": "asha", "password": "password123"}
        token = c.post("/api/register", json=creds).json()["token"]
        assert c.post("/api/register", json=creds).status_code == 409
        assert c.post("/api/login", json={**creds, "password": "wrongpass1"}).status_code == 401
        h = {"Authorization": f"Bearer {token}"}
        top = c.post("/api/crop", json=FARM, headers=h).json()["recommendations"]
        assert top[0]["crop"] == "rice"
        assert abs(sum(r["suggested_hectares"] for r in top) - 2) < 0.05
        assert c.post("/api/crop", json={**FARM, "ph": 20}, headers=h).status_code == 422
        buf = io.BytesIO()
        Image.new("RGB", (256, 256), "green").save(buf, "JPEG")
        r = c.post("/api/disease", files={"file": ("leaf.jpg", buf.getvalue())}, headers=h)
        assert r.status_code == 200 and len(r.json()["predictions"]) == 3
        assert c.post("/api/disease", files={"file": ("x.jpg", b"nope")}, headers=h).status_code == 400
        assert not any(s["women_focus"] for s in c.get("/api/schemes").json())
        assert c.get("/api/schemes?woman=true").json()[0]["women_focus"]
        assert len(c.get("/api/history", headers=h).json()) == 2
